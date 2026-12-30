import importlib.util
import json
import pathlib
import sys

import pytest

root=pathlib.Path(__file__).parents[1]/"deploy/cloudflare"
sys.path.insert(0,str(root))
try:
    spec=importlib.util.spec_from_file_location("cloudflare_publish",root/"publish.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
finally:
    sys.path.remove(str(root))

def vid(x):
    return "00000000-0000-0000-0000-"+str(x).zfill(12)

def key(x):
    return "pdf/"+str(x).zfill(64)+".pdf"

def test_active_version_rejects_traffic_split(monkeypatch):
    monkeypatch.setattr(mod,"api",lambda *_:{"deployments":[{"versions":[{"version_id":vid(1),"percentage":50},{"version_id":vid(2),"percentage":50}]}]})
    with pytest.raises(RuntimeError,match="split"):mod.active_version("token")
    monkeypatch.setattr(mod,"api",lambda *_:{"deployments":[{"versions":[{"version_id":vid(1),"percentage":100}]}]})
    assert mod.active_version("token")==vid(1)

def synthetic(tmp_path,monkeypatch,fail=False,same_pdf=False):
    config=tmp_path/"config";config.mkdir()
    worker=config/"worker-token.json";worker.write_text('{"value":"test"}');worker.chmod(0o600)
    initial={"active":{"version":vid(2),"pdf_key":key(2)},"previous":{"version":vid(1),"pdf_key":key(1)},"retired":[]}
    mod.atomic_json(config/"verified-release.json",initial)
    active=[vid(2)];deleted=[]
    class Client:
        def delete_object(self, Bucket, Key):
            assert Bucket==mod.BUCKET
            deleted.append(Key)
    def prepare(source,output,*args):
        output.mkdir()
        (output/"manifest.json").write_text(json.dumps({"pdf":{"key":key(2) if same_pdf else key(3)}}))
        (output/"wrangler.json").write_text('{"vars":{}}')
    def verify(*args):
        if fail:raise RuntimeError("HTTP mismatch")
    def activate(token,version,message):active[0]=version
    monkeypatch.setattr(mod.time,"sleep",lambda *_:None)
    monkeypatch.setattr(mod,"prepare",prepare)
    monkeypatch.setattr(mod,"active_version",lambda token:active[0])
    monkeypatch.setattr(mod,"upload_pdf",lambda *args:Client())
    monkeypatch.setattr(mod,"upload_version",lambda *args:vid(3))
    monkeypatch.setattr(mod,"activate",activate)
    monkeypatch.setattr(mod,"verify_http",verify)
    return config,initial,active,deleted

def test_success_keeps_active_and_previous(tmp_path,monkeypatch):
    config,initial,active,deleted=synthetic(tmp_path,monkeypatch)
    mod.publish(tmp_path,config,"staging")
    assert active==[vid(3)]
    assert deleted==[key(1)]
    assert mod.private_json(config/"verified-release.json")["previous"]==initial["active"]

def test_failed_verification_rolls_back_and_keeps_all_media(tmp_path,monkeypatch):
    config,initial,active,deleted=synthetic(tmp_path,monkeypatch,fail=True)
    with pytest.raises(RuntimeError,match="HTTP mismatch"):
        mod.publish(tmp_path,config,"staging")
    assert active==[vid(2)]
    assert deleted==[]
    assert mod.private_json(config/"verified-release.json")==initial

def test_identical_pdf_keeps_shared_key(tmp_path,monkeypatch):
    config,initial,active,deleted=synthetic(tmp_path,monkeypatch,same_pdf=True)
    mod.publish(tmp_path,config,"staging")
    assert deleted==[key(1)]
    assert mod.private_json(config/"verified-release.json")["active"]["pdf_key"]==key(2)
