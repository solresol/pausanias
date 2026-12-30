import importlib.util
import json
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location("cloudflare_prepare",Path(__file__).parents[1]/"deploy/cloudflare/prepare.py")
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

def fixture(base):
    source=base/"source"
    (source/"graphic-book").mkdir(parents=True)
    (source/"graphic-book/pausanias-graphic-book.pdf").write_bytes(b"%PDF-hello")
    (source/"index.html").write_text("home")
    (source/"graphic-book/1").mkdir()
    (source/"graphic-book/1/2.html").write_text("read")
    return source

def test_prepare_produces_asset_snapshot_and_immutable_pdf(tmp_path):
    src=fixture(tmp_path)
    output=tmp_path/"release"
    mod.prepare(src,output,"pausanias-static",True)
    result=json.loads((output/"manifest.json").read_text())
    assert result["public_files"]==3
    assert result["assets"]==4
    assert result["pdf"]["key"].endswith(result["pdf"]["sha256"]+".pdf")
    assert (output/"graphic-book.pdf").read_bytes()==b"%PDF-hello"
    assert not (output/"assets/graphic-book/pausanias-graphic-book.pdf").exists()
    assert "2.html" in (output/"assets/graphic-book/1/index.html").read_text()
    assert "pausanias-graphic-book.pdf" in (output/"assets/graphic-book/index.html").read_text()
    config=json.loads((output/"wrangler.json").read_text())
    assert config["routes"]==[] and config["vars"]["ALLOW_PRODUCTION"]=="false"

@pytest.mark.parametrize("name", [".env","pausanias.sqlite","secrets.db","script.py","private.json","private/page.html"])
def test_reject_nonpublic_paths(tmp_path,name):
    src=fixture(tmp_path)
    (src/name).parent.mkdir(parents=True,exist_ok=True)
    (src/name).write_bytes(b"unexpected")
    with pytest.raises(ValueError):mod.prepare(src,tmp_path/"release","pausanias-static",True)

def test_reject_symlink(tmp_path):
    src=fixture(tmp_path)
    (src/"copy.html").symlink_to(src/"index.html")
    with pytest.raises(ValueError):mod.prepare(src,tmp_path/"release","pausanias-static",True)
