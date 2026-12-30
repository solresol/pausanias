#!/usr/bin/env python3
"""Prepare a public Pausanias snapshot, never publishing source or DB files."""
import argparse
import hashlib
import html
import json
import pathlib
import shutil
import urllib.parse
from email.utils import formatdate

PDF = pathlib.PurePosixPath("graphic-book/pausanias-graphic-book.pdf")
MAX_ASSET_SIZE = 25 * 2**20
MAX_ASSETS = 20_000
ALLOWED = {".html", ".css", ".js", ".png", ".jpg", ".jpeg", ".webp", ".svg",
           ".pdf", ".docx", ".csv", ".json"}
PUBLIC_DIRS={"analysis","annotations","css","grammar","graphic-book","lemmas","map",
             "mythic","network_analysis","network_viz","place_pairs","places","progress",
             "sentences","skepticism","texts","translation","translation_length"}
PUBLIC_ROOT={"index.html","mythic.html","mythic_words.html","sentence_mythic_words.html",
             "sentence_skeptic_words.html","sentences.html","skeptic_words.html","skepticism.html",
             "pausanias.pdf","pausanias-greek.pdf","pausanias-greek-checklist.pdf",
             "pausanias-greek-english-parallel.pdf","pausanias-greek-markup.pdf","pausanias-greek-markup.docx"}

def sha_file(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def prepare(source, output, worker_name, workers_dev):
    if output.exists():
        raise ValueError("Output must be a fresh directory")
    output.mkdir(parents=True)
    assets = output / "assets"
    assets.mkdir()
    dirs = {""}
    index = {}
    total = 0
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        if any(part.startswith(".") for part in relative.parts):
            raise ValueError(f"Hidden paths are forbidden: {relative}")
        if path.is_symlink():
            raise ValueError(f"Symlinks are forbidden: {relative}")
        if path.is_dir():
            continue
        if (not path.is_file() or path.suffix.lower() not in ALLOWED or
            (len(relative.parts)==1 and relative.name not in PUBLIC_ROOT) or
            (len(relative.parts)>1 and relative.parts[0] not in PUBLIC_DIRS)):
            raise ValueError(f"Unexpected public file: {relative}")
        name = relative.as_posix()
        for parent in relative.parents:
            dirs.add("" if parent == pathlib.Path(".") else parent.as_posix())
        size = path.stat().st_size
        sha = sha_file(path)
        index[name] = {"size":size, "sha256":sha}
        total += size
        if relative == PDF:
            if size == 0:
                raise ValueError("Empty graphic book PDF")
            shutil.copy2(path, output / "graphic-book.pdf")
            continue
        if size > MAX_ASSET_SIZE:
            raise ValueError(f"File exceeds Static Assets limit: {name}")
        target = assets / relative
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,target)
    if "index.html" not in index or PDF.as_posix() not in index:
        raise ValueError("Required page or PDF missing")
    # Existing OpenBSD directory indexes have no explicit files in some
    # directories. Generate equivalent listings so all directory URLs survive.
    generated_listings=[]
    for directory in sorted(dirs):
        target = assets / directory / "index.html"
        if target.exists():
            continue
        parent=pathlib.PurePosixPath(directory)
        title="Index of /"+(directory + "/" if directory else "")
        children=set()
        for name in index:
            rel=pathlib.PurePosixPath(name)
            if parent in rel.parents:
                remainder=rel.relative_to(parent)
                child=remainder.parts[0]+("/" if len(remainder.parts)>1 else "")
                children.add(child)
        links = [] if not directory else ['<li><a href="../">Parent directory</a></li>']
        links += [f'<li><a href="{urllib.parse.quote(x,safe="/")}">{html.escape(x)}</a></li>'
                  for x in sorted(children)]
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{html.escape(title)}</title><h1>{html.escape(title)}</h1><ul>{"".join(links)}</ul></html>\n',encoding="utf-8")
        generated_listings.append(target.relative_to(assets).as_posix())
    count=sum(1 for p in assets.rglob("*") if p.is_file())
    if count > MAX_ASSETS:
        raise ValueError(f"{count} static assets exceeds the free plan limit")
    pdf={**index[PDF.as_posix()], "last_modified": formatdate((source/PDF).stat().st_mtime, usegmt=True)}
    pdf_key="pdf/"+pdf["sha256"]+".pdf"
    (output/"routes.mjs").write_text("export const directories = new Set("+json.dumps(sorted(dirs))+");\n"
                              "export const pdf = "+json.dumps({**pdf,"key":pdf_key})+";\n",encoding="utf-8")
    shutil.copyfile(pathlib.Path(__file__).with_name("worker.mjs"), output/"worker.mjs")
    config={
        "name":worker_name,
        "main":"worker.mjs",
        "compatibility_date":"2026-12-30",
        "workers_dev":workers_dev,
        "preview_urls":False,
        "assets":{
            "directory":"assets",
            "binding":"ASSETS",
            "html_handling":"none",
            "not_found_handling":"none",
        },
        "r2_buckets":[{"binding":"LARGE_MEDIA","bucket_name":"pausanias-large-media"}],
        "vars":{"ALLOW_PRODUCTION":"false"},
        "routes":[],
    }
    (output/"wrangler.json").write_text(json.dumps(config,indent=2)+"\n")
    receipt={"public_files":len(index),"original_bytes":total,"assets":count,
             "synthetic_listings":generated_listings,"pdf":{**pdf,"key":pdf_key},
             "files":index}
    (output/"manifest.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in receipt.items() if k not in {"files","synthetic_listings"}},sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=pathlib.Path)
    p.add_argument("output",type=pathlib.Path)
    p.add_argument("--worker-name",default="pausanias-static")
    p.add_argument("--workers-dev",action="store_true")
    args=p.parse_args()
    prepare(args.source.resolve(),args.output.resolve(),args.worker_name,args.workers_dev)
