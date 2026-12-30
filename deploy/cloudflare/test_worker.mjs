import assert from "node:assert/strict";
import {test} from "node:test";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import {pathToFileURL} from "node:url";

const temp=await fs.mkdtemp(path.join(os.tmpdir(),"pausanias-worker-test."));
await fs.copyFile(new URL("./worker.mjs",import.meta.url),path.join(temp,"worker.mjs"));
const bytes=new TextEncoder().encode("%PDF-12345");
const pdf={key:"pdf/x.pdf",size:bytes.byteLength,sha256:"example",last_modified:"Wed, 30 Dec 2026 00:00:00 GMT"};
await fs.writeFile(path.join(temp,"routes.mjs"),"export const directories=new Set(['','texts']); export const pdf="+JSON.stringify(pdf));
const {serve}=await import(pathToFileURL(path.join(temp,"worker.mjs")));
const env={
  ASSETS:{fetch:async req=>new Response(req.method==="HEAD"?null:"response:"+new URL(req.url).pathname)},
  LARGE_MEDIA:{
    head:async ()=>({size:bytes.byteLength}),
    get:async (key,opts)=>({
      size:bytes.byteLength,
      body:opts?.range?bytes.slice(opts.range.offset,opts.range.offset+opts.range.length):bytes
    })
  }
};
const request=(p,opts)=>new Request("https://pausanias-static.ifost.workers.dev"+p,opts);
const PDF="/graphic-book/pausanias-graphic-book.pdf";
test("legacy directory routes and canonical slash",async()=>{
  const r=await serve(request("/texts"),env);
  assert.equal(r.status,301);
  assert.equal(r.headers.get("location"),"https://pausanias-static.ifost.workers.dev/texts/");
  assert.equal(await (await serve(request("/texts/"),env)).text(),"response:/texts/index.html");
  assert.equal(await (await serve(request("/"),env)).text(),"response:/index.html");
});
test("unknown paths, database and dot paths are not exposed",async()=>{
  for (const p of ["/missing","/pausanias.sqlite","/.git/config","/%2eenv","/texts/%5cprivate"]) {
    assert.equal((await serve(request(p),env)).status,404);
  }
  assert.equal((await serve(request("/",{method:"POST"}),env)).status,405);
});
test("production fallback is gated before cutover",async()=>{
  assert.equal((await serve(new Request("https://pausanias.symmachus.org/"),env)).status,404);
});
test("PDF whole, metadata, conditional and partial requests",async()=>{
  const r=await serve(request(PDF),env);
  assert.equal(r.status,200);
  assert.equal(r.headers.get("content-type"),"application/pdf");
  assert.equal(r.headers.get("content-length"),String(bytes.length));
  assert.equal(await r.text(),new TextDecoder().decode(bytes));
  const head=await serve(request(PDF,{method:"HEAD"}),env);
  assert.equal(head.headers.get("content-length"),String(bytes.length));
  assert.equal(await head.text(),"");
  const part=await serve(request(PDF,{headers:{Range:"bytes=0-4"}}),env);
  assert.equal(part.status,206);
  assert.equal(await part.text(),"%PDF-");
  assert.equal(part.headers.get("content-range"),`bytes 0-4/${bytes.length}`);
  const suffix=await serve(request(PDF,{headers:{Range:"bytes=-2"}}),env);
  assert.equal(suffix.status,206);
  assert.equal(await suffix.text(),"45");
  const invalid=await serve(request(PDF,{headers:{Range:"bytes=1000-"}}),env);
  assert.equal(invalid.status,416);
  const cached=await serve(request(PDF,{headers:{"If-None-Match":'"sha256-example"'}}),env);
  assert.equal(cached.status,304);
  const since=await serve(request(PDF,{headers:{"If-Modified-Since":pdf.last_modified}}),env);
  assert.equal(since.status,304);
  const ifRange=await serve(request(PDF,{headers:{Range:"bytes=0-4","If-Range":"wrong"}}),env);
  assert.equal(ifRange.status,200);
});
test("missing or mismatched PDF fails closed",async()=>{
  const r=await serve(request(PDF),{...env,LARGE_MEDIA:{get:async()=>null}});
  assert.equal(r.status,503);
});
