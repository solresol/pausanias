#!/usr/bin/env python3
"""Bounded, versioned Pausanias publication after operator bootstrapping.

Only exact scoped tokens from a private service-account config are accepted.
The daily publisher never sets routes/DNS or touches Merah, and removes only
superseded, verified, content-addressed derivatives in its dedicated bucket.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from prepare import prepare, sha_file, PDF

ACCOUNT = "ae72387c8418083bd9123b3da4a4578d"
WORKER = "pausanias-static"
BUCKET = "pausanias-large-media"
BUCKET_LIMIT = 500_000_000
ACCOUNT_LIMIT = 9_500_000_000
WRANGLER = ["npx","--yes","wrangler@4.177.0"]
VERSION = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
KEY = re.compile(r"pdf/[0-9a-f]{64}\.pdf\Z")
STAGE_URL = "https://pausanias-static.ifost.workers.dev"
PRODUCTION_URL = "https://pausanias.symmachus.org"

def private_json(path):
    st=path.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o077 or st.st_uid!=os.getuid():
        raise RuntimeError("Credential/state must be regular, owner-only file: "+path.name)
    return json.loads(path.read_text())

def atomic_json(path, value):
    fd,name=tempfile.mkstemp(dir=path.parent,prefix=".state-")
    try:
        with os.fdopen(fd,"w") as f:
            json.dump(value,f,sort_keys=True,indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name): os.unlink(name)

def api(token, path, body=None):
    headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"}
    req=urllib.request.Request("https://api.cloudflare.com/client/v4"+path,
                       headers=headers, data=json.dumps(body).encode() if body else None,
                       method="POST" if body else "GET")
    with urllib.request.urlopen(req,timeout=45) as r:
        data=json.load(r)
    if not data.get("success"):
        raise RuntimeError("Cloudflare API failed (details suppressed)")
    return data["result"]

DEPLOYMENTS=f"/accounts/{ACCOUNT}/workers/scripts/{WORKER}/deployments"

def active_version(token):
    result=api(token, DEPLOYMENTS)
    deployments=result["deployments"] if isinstance(result,dict) else result
    if not deployments: raise RuntimeError("No active deployment")
    deployment=deployments[0]
    versions=deployment["versions"]
    if len(versions)!=1 or versions[0]["percentage"]!=100:
        raise RuntimeError("Unexpected traffic split; operator review needed")
    version=versions[0]["version_id"]
    if not VERSION.fullmatch(version):raise RuntimeError("Invalid active version")
    return version

def activate(token, version, message):
    if not VERSION.fullmatch(version):raise RuntimeError("Invalid version identifier")
    api(token, DEPLOYMENTS, {"strategy":"percentage","versions":[{"version_id":version,"percentage":100}],
                            "annotations":{"workers/message":message}})
    for _ in range(5):
        if active_version(token)==version:return
        time.sleep(2)
    raise RuntimeError("Deployment readback did not match")

def read_hash(stream):
    h=hashlib.sha256()
    while block:=stream.read(2**20):
        h.update(block)
    return h.hexdigest()

def open_http(url, method="GET", headers=None):
    headers={"Accept-Encoding":"identity","User-Agent":"Pausanias-Release-Verification/1.0",**(headers or {})}
    req=urllib.request.Request(url,method=method,headers=headers)
    return urllib.request.urlopen(req,timeout=60)

# The existing production host has Cloudflare Web Analytics enabled. It
# injects its established external script into HTML for some clients only;
# verify the entire rest of the payload byte-for-byte, and do not strip other
# HTML or any script with a different analytics token or source.
RUM_BEACON = re.compile(
    rb'<script type="module" src="https://static\.cloudflareinsights\.com/beacon\.min\.js/v[a-zA-Z0-9]+" '
    rb'integrity="sha512-[A-Za-z0-9+/=]+" data-cf-beacon=\'\{"version":"[0-9.]+","token":"48c15492f2ee4824bab77e36a590a8ef","r":1,"spa":2\}\' '
    rb'crossorigin="anonymous"></script>\n(?=</body>)'
)

def public_hash(stream, base, path):
    if base != PRODUCTION_URL or not path.endswith(".html"):
        return read_hash(stream)
    data=stream.read()
    matches=list(RUM_BEACON.finditer(data))
    if len(matches)==1:
        m=matches[0]
        data=data[:m.start()]+data[m.end():]
    return hashlib.sha256(data).hexdigest()

def url_for(base, path):
    return base+urllib.parse.quote("/"+path.lstrip("/"),safe="/")

class PreviousAsset(RuntimeError):
    """The public edge still serves an exact asset from the outgoing release."""


def verify_asset(base, path, expected, outgoing, *, alias=None):
    """Distinguish known outgoing bytes from any other verification failure."""
    with open_http(url_for(base, path if alias is None else alias)) as response:
        actual = public_hash(response, base, path)
        if response.status == 200 and actual == expected:
            return
        old = outgoing.get("files", {}).get(path, {}).get("sha256")
        detail = (f"Published byte mismatch: {path} status={response.status} "
                  f"expected={expected} actual={actual} cache={response.headers.get('CF-Cache-Status')}")
        if response.status == 200 and actual == old:
            raise PreviousAsset(detail)
        raise RuntimeError(detail)


def verify_after_activation(base, receipt, outgoing):
    """Allow extra propagation time only for an exact outgoing digest."""
    deadline = time.monotonic() + 60
    failures = 0
    while True:
        try:
            verify_http(base, receipt, outgoing)
            return
        except PreviousAsset as exc:
            if time.monotonic() >= deadline:
                raise
            print(f"Waiting for release propagation. {exc}", flush=True)
        except Exception:
            failures += 1
            if failures >= 3:
                raise
        time.sleep(3)


def verify_http(base, receipt, outgoing):
    # Hash exact public paths across each major family and deterministic
    # representative image/data files. All static asset bytes were separately
    # validated before uploading, and Wrangler's manifest is content addressed.
    files=receipt["files"]
    picks={"index.html","css/style.css","graphic-book/index.html"}
    for prefix in ("texts/","grammar/","annotations/","translation/","analysis/","lemmas/","places/","progress/","network_viz/","graphic-book/images/"):
        choices=sorted(k for k in files if k.startswith(prefix))
        if choices: picks.update((choices[0],choices[-1]))
    for path in sorted(picks):
        if path not in files:raise RuntimeError("Required public file missing: "+path)
        verify_asset(base, path, files[path]["sha256"], outgoing)
    for p in ("","texts/","graphic-book/"):
        verify_asset(base, p+"index.html", files[p+"index.html"]["sha256"], outgoing, alias=p)
    # Preserve OpenBSD's directory redirect rather than silently serving a
    # duplicate alias. Do not let urllib follow the response.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    opener=urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(urllib.request.Request(base+"/texts",headers={"User-Agent":"Pausanias-Release-Verification/1.0"}),timeout=30):raise RuntimeError("Directory redirect missing")
    except urllib.error.HTTPError as e:
        if e.code!=301 or e.headers["Location"]!=base+"/texts/":raise RuntimeError("Directory redirect mismatch")
    # Verify independent media response and range bytes.
    media=receipt["pdf"]
    pdf_url=url_for(base,PDF.as_posix())
    with open_http(pdf_url,"HEAD") as r:
        if r.status!=200 or int(r.headers["Content-Length"])!=media["size"] or "application/pdf" not in r.headers["Content-Type"] or r.headers["ETag"]!='"sha256-'+media["sha256"]+'"':
            raise RuntimeError("PDF HEAD mismatch")
    with open_http(pdf_url,headers={"Range":"bytes=0-4"}) as r:
        if r.status!=206 or r.read()!=b"%PDF-" or r.headers["Content-Range"]!=f"bytes 0-4/{media['size']}":
            raise RuntimeError("PDF range mismatch")
    for p in ("pausanias.sqlite",".git/config","__pausanias_missing_path__"):
        try:
            with open_http(url_for(base,p)): raise RuntimeError("Forbidden path unexpectedly served: "+p)
        except urllib.error.HTTPError as e:
            if e.code!=404:raise
    print(f"Verified {len(picks)} exact file digests, three directory aliases and PDF metadata/range; forbidden paths 404")

def r2_client(token):
    import boto3
    from botocore.config import Config
    return boto3.client("s3",endpoint_url=f"https://{ACCOUNT}.r2.cloudflarestorage.com",
        aws_access_key_id=token["id"],
        aws_secret_access_key=hashlib.sha256(token["value"].encode()).hexdigest(),
        region_name="auto",config=Config(retries={"max_attempts":4,"mode":"standard"},
                                           request_checksum_calculation="when_required",
                                           response_checksum_validation="when_required"))

def list_pdf(client):
    out={}
    for page in client.get_paginator("list_objects_v2").paginate(Bucket=BUCKET):
        for obj in page.get("Contents",[]):
            key=obj["Key"]
            if not KEY.fullmatch(key):raise RuntimeError("Dedicated bucket contains unknown object")
            out[key]=obj["Size"]
    return out

def verify_object(client, media):
    response=client.get_object(Bucket=BUCKET,Key=media["key"])
    with response["Body"] as body:
        actual=read_hash(body)
    if response["ContentLength"]!=media["size"] or actual!=media["sha256"]:
        raise RuntimeError("Stored PDF digest mismatch")

def upload_pdf(config, receipt, release):
    token=private_json(config/"r2-token.json")
    media=receipt["pdf"]
    if not KEY.fullmatch(media["key"]):raise RuntimeError("Invalid PDF key")
    client=r2_client(token)
    current=list_pdf(client)
    extra=0 if media["key"] in current else media["size"]
    metrics=api(private_json(config/"metrics-token.json")["value"],f"/accounts/{ACCOUNT}/r2/metrics")
    usage=metrics["standard"]["published"]["payloadSize"]+metrics["standard"]["published"].get("metadataSize",0)
    if sum(current.values())+extra>BUCKET_LIMIT or usage+extra>ACCOUNT_LIMIT:
        raise RuntimeError("Publication would exceed conservative free R2 storage guard")
    if media["key"] not in current:
        from boto3.s3.transfer import TransferConfig
        client.upload_file(str(release/"graphic-book.pdf"),BUCKET,media["key"],
                           ExtraArgs={"ContentType":"application/pdf"},
                           Config=TransferConfig(multipart_threshold=32*2**20,multipart_chunksize=16*2**20,max_concurrency=6))
    verify_object(client,media)
    return client

def upload_version(config, release, receipt):
    env=os.environ.copy()
    env.pop("CLOUDFLARE_API_KEY",None);env.pop("CLOUDFLARE_EMAIL",None)
    token=private_json(config/"worker-token.json")["value"]
    env.update({"CLOUDFLARE_API_TOKEN":token,"CLOUDFLARE_ACCOUNT_ID":ACCOUNT,
                "WRANGLER_SEND_METRICS":"false","WRANGLER_HIDE_BANNER":"true"})
    tag="pausanias-"+uuid.uuid4().hex[:20]
    proc=subprocess.run(WRANGLER+["versions","upload","--config","wrangler.json","--tag",tag,
                                  "--message",f"Pausanias {receipt['public_files']} public files"],
                       cwd=release,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                       text=True,timeout=1800)
    # Do not copy full command output into cron Slack notifications.
    if proc.returncode:
        raise RuntimeError("Wrangler version upload failed")
    line=next((l for l in proc.stdout.splitlines() if "Worker Version ID" in l),None)
    match=VERSION.search(line or "")
    if not match:raise RuntimeError("Wrangler did not return a verified version ID")
    return match.group()

def publish(source, config, mode):
    state_path=config/"verified-release.json"
    state=private_json(state_path)
    active=state["active"]
    previous=state.get("previous")
    token=private_json(config/"worker-token.json")["value"]
    base=PRODUCTION_URL if mode=="production" else STAGE_URL
    if active_version(token)!=active["version"]:
        raise RuntimeError("Deployment changed outside publisher; operator reconciliation required")
    with tempfile.TemporaryDirectory(prefix="pausanias-release.") as scratch:
        release=pathlib.Path(scratch)/"release"
        prepare(source,release,WORKER,mode!="production")
        if mode in {"production","production-canary"}:
            p=release/"wrangler.json"; settings=json.loads(p.read_text())
            settings["vars"]["ALLOW_PRODUCTION"]="true"
            p.write_text(json.dumps(settings,indent=2)+"\n")
        receipt=json.loads((release/"manifest.json").read_text())
        client=upload_pdf(config,receipt,release)
        version=upload_version(config,release,receipt)
        if active_version(token)!=active["version"]:raise RuntimeError("Concurrent publication detected")
        manifest = config / "published-manifest.json"
        outgoing = private_json(manifest) if manifest.exists() else {}
        activate(token,version,"Pausanias validated immutable release")
        try:
            verify_after_activation(base, receipt, outgoing)
            if active_version(token) != version:
                raise RuntimeError("Concurrent publication during verification")
        except Exception:
            if active_version(token)==version:
                activate(token,active["version"],"Rollback after failed Pausanias verification")
                if outgoing:
                    verify_after_activation(base, outgoing, receipt)
            raise
        new_entry={"version":version,"pdf_key":receipt["pdf"]["key"],
                   "manifest_sha256":sha_file(release/"manifest.json")}
        retired=state.get("retired",[])
        if previous and previous["pdf_key"] not in {new_entry["pdf_key"],active["pdf_key"]}:
            retired.append(previous["pdf_key"])
        retired=list(sorted(set(retired)-{new_entry["pdf_key"],active["pdf_key"]}))
        new_state={"active":new_entry,"previous":active,"retired":retired}
        if (config/"published-manifest.json").exists():
            atomic_json(config/"previous-manifest.json",private_json(config/"published-manifest.json"))
        atomic_json(config/"published-manifest.json",receipt)
        atomic_json(state_path,new_state)
        # Only older, known verified derived media files. Never remove arbitrary
        # keys or active/previous versions (including identical-content releases).
        for key in retired.copy():
            if not KEY.fullmatch(key):raise RuntimeError("Invalid retired key; refusing deletion")
            if active_version(token)!=version:raise RuntimeError("Concurrent deployment; no pruning")
            client.delete_object(Bucket=BUCKET,Key=key)
            retired.remove(key)
            atomic_json(state_path,new_state)
        print("Verified active Cloudflare release:",version)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=pathlib.Path)
    p.add_argument("--config",type=pathlib.Path,default=pathlib.Path.home()/".config/pausanias-cloudflare")
    p.add_argument("--mode",choices=["staging","production-canary","production"],required=True)
    args=p.parse_args()
    publish(args.source.resolve(),args.config.resolve(),args.mode)
