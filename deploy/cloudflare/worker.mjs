import { directories, pdf } from "./routes.mjs";

const PDF_PATH = "/graphic-book/pausanias-graphic-book.pdf";
const notFound = () => new Response("Not found", {status:404});
const unavailable = () => new Response("Media unavailable", {status:503, headers:{"Retry-After":"60"}});
const canonical = "pausanias.symmachus.org";

function parseRange(value, size) {
  if (value == null) return null;
  const m = /^bytes=(\d*)-(\d*)$/.exec(value);
  if (!m || (!m[1] && !m[2])) return false;
  if (!m[1]) {
    const suffix=Number(m[2]);
    if (!Number.isSafeInteger(suffix) || suffix<=0) return false;
    const length=Math.min(suffix,size);
    return {offset:size-length,length};
  }
  const offset=Number(m[1]);
  const end=m[2] ? Number(m[2]) : size-1;
  if (!Number.isSafeInteger(offset) || !Number.isSafeInteger(end) || offset>=size || end<offset) return false;
  return {offset,length:Math.min(end,size-1)-offset+1};
}

export async function serve(request, env, routeDirs=directories, media=pdf) {
  const url=new URL(request.url);
  const path=url.pathname;
  const method=request.method;
  if (method!=="GET" && method!=="HEAD") return new Response("Method not allowed",{status:405,headers:{Allow:"GET, HEAD"}});
  // The production host is opt-in. ACME must keep reaching Merah while
  // the rollback origin is retained.
  const allowProduction = env.ALLOW_PRODUCTION==="true";
  if (url.hostname===canonical && !allowProduction) return notFound();
  if (allowProduction && url.hostname===canonical && /^\/\.well-known\/acme-challenge\/[A-Za-z0-9_-]+$/.test(path)) {
    return fetch(request);
  }
  let decoded;
  try { decoded=decodeURIComponent(path); } catch { return notFound(); }
  if (decoded.includes("\\") || decoded.split("/").some(s=>s.startsWith("."))) return notFound();
  if (decoded===PDF_PATH) {
    const etag='"sha256-'+media.sha256+'"';
    const headers=new Headers({
      "Content-Type":"application/pdf",
      "ETag":etag,
      "Accept-Ranges":"bytes",
      "Last-Modified":media.last_modified,
      "Cache-Control":"public, max-age=300",
      "X-Content-Type-Options":"nosniff",
    });
    const ifNoneMatch=request.headers.get("if-none-match");
    const since=request.headers.get("if-modified-since");
    if (ifNoneMatch?.split(",").map(s=>s.trim()).some(s=>s===etag||s==="*") ||
        (!ifNoneMatch && since && Date.parse(since)>=Date.parse(media.last_modified))) {
      return new Response(null,{status:304,headers});
    }
    let rangeHeader=request.headers.get("range");
    if (method==="HEAD" || (rangeHeader && request.headers.get("if-range") && request.headers.get("if-range")!==etag && request.headers.get("if-range")!==media.last_modified)) {
      rangeHeader=null;
    }
    const range=parseRange(rangeHeader,media.size);
    if (range===false) {
      headers.set("Content-Range","bytes */"+media.size);
      return new Response(null,{status:416,headers});
    }
    try {
      const object=method==="HEAD" ? await env.LARGE_MEDIA.head(media.key) :
          await env.LARGE_MEDIA.get(media.key,range ? {range}:undefined);
      if (!object || object.size!==media.size) return unavailable();
      headers.set("Content-Length",String(range ? range.length : media.size));
      if (range) headers.set("Content-Range",`bytes ${range.offset}-${range.offset+range.length-1}/${media.size}`);
      return new Response(method==="HEAD"?null:object.body,{status:range?206:200,headers});
    } catch { return unavailable(); }
  }
  // Assets handling 'none' preserves .html URLs. Match only genuine directory
  // URLs and leave unknown file/path requests at 404 (no origin fallback).
  const dir=decoded.replace(/^\//,"").replace(/\/$/,"");
  if (routeDirs.has(dir)) {
    if (!decoded.endsWith("/")) {
      url.pathname=path+"/";
      return Response.redirect(url.toString(),301);
    }
    url.pathname=path+"index.html";
    const rewritten=new Request(url.toString(),{method,headers:request.headers});
    return env.ASSETS.fetch(rewritten);
  }
  return notFound();
}
export default {fetch: (request, env) => serve(request, env)};
