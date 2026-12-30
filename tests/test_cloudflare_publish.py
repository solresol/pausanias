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

def test_canonical_rum_beacon_preserves_all_other_bytes():
    import io
    import hashlib
    data=b"<html>\n<body>\ncontent\n</body></html>\n"
    beacon=(b'<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js/vABC123" '
            b'integrity="sha512-ABC123==" data-cf-beacon=\'{"version":"2024.11.0",'
            b'"token":"48c15492f2ee4824bab77e36a590a8ef","r":1,"spa":2}\' '
            b'crossorigin="anonymous"></script>\n')
    decorated=data.replace(b"</body>",beacon+b"</body>")
    sha=hashlib.sha256(data).hexdigest()
    assert mod.public_hash(io.BytesIO(data),mod.PRODUCTION_URL,"index.html")==sha
    assert mod.public_hash(io.BytesIO(decorated),mod.PRODUCTION_URL,"index.html")==sha
    assert mod.public_hash(io.BytesIO(decorated),mod.STAGE_URL,"index.html")!=sha
    assert mod.public_hash(io.BytesIO(decorated),mod.PRODUCTION_URL,"data.json")!=sha
    assert mod.public_hash(io.BytesIO(decorated.replace(b"content",b"other")),mod.PRODUCTION_URL,"index.html")!=sha
    assert mod.public_hash(io.BytesIO(decorated.replace(b"48c15492",b"11111111")),mod.PRODUCTION_URL,"index.html")!=sha
    assert mod.public_hash(io.BytesIO(data.replace(b"</body>",beacon+beacon+b"</body>")),mod.PRODUCTION_URL,"index.html")!=sha


def test_wait_for_known_previous_bytes_only(monkeypatch):
    import io
    import hashlib
    old = {"files": {"index.html": {"sha256": hashlib.sha256(b"old").hexdigest()}}}
    expected = hashlib.sha256(b"new").hexdigest()
    replies = [b"old"] * 4 + [b"new"]

    def get(url):
        assert url == mod.PRODUCTION_URL + "/"
        response = io.BytesIO(replies.pop(0))
        response.headers = {}
        response.status = 200
        return response

    monkeypatch.setattr(mod, "open_http", get)
    monkeypatch.setattr(mod.time, "sleep", lambda _: None)
    monkeypatch.setattr(mod, "verify_http", lambda base, receipt, outgoing:
                        mod.verify_asset(base, "index.html", expected, outgoing, alias=""))
    mod.verify_after_activation(mod.PRODUCTION_URL, {}, old)
    assert not replies
    replies.extend([b"unknown"] * 3)
    with pytest.raises(RuntimeError, match="Published byte mismatch") as error:
        mod.verify_after_activation(mod.PRODUCTION_URL, {}, old)
    assert not isinstance(error.value, mod.PreviousAsset)
    assert not replies


def test_persistent_previous_bytes_roll_back(tmp_path, monkeypatch):
    config, initial, active, deleted = synthetic(tmp_path, monkeypatch)
    mod.atomic_json(config / "published-manifest.json", {"prior": True})
    ticks = iter([0, 1, 61, 62])
    monkeypatch.setattr(mod.time, "monotonic", lambda: next(ticks))

    def verify(base, receipt, outgoing):
        if active[0] == vid(3):
            raise mod.PreviousAsset("old bytes")
        assert receipt == {"prior": True}
        assert outgoing["pdf"]["key"] == key(3)

    monkeypatch.setattr(mod, "verify_http", verify)
    with pytest.raises(mod.PreviousAsset):
        mod.publish(tmp_path, config, "production")
    assert active == [vid(2)]
    assert not deleted
    assert mod.private_json(config / "verified-release.json") == initial


def test_concurrent_activation_does_not_overwrite_or_roll_back(tmp_path, monkeypatch):
    config, initial, active, deleted = synthetic(tmp_path, monkeypatch)

    def concurrent_change(*args):
        active[0] = vid(4)

    monkeypatch.setattr(mod, "verify_http", concurrent_change)
    with pytest.raises(RuntimeError, match="Concurrent publication"):
        mod.publish(tmp_path, config, "production")
    assert active == [vid(4)]
    assert not deleted
    assert mod.private_json(config / "verified-release.json") == initial
