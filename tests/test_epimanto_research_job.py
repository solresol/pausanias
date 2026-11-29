from datetime import datetime, timezone
import io
import json

import pytest

from epimanto_research_job import CAP, MODEL, model_select, render, run_probe, save

MOMENT = datetime(2026, 12, 7, tzinfo=timezone.utc)
CONTEXT = {"available": ["roles"], "previous": []}


def fake_response(reply="roles"):
    return io.BytesIO(json.dumps({
        "model": MODEL, "status": "completed", "id": "test-response",
        "usage": {"input_tokens": 300, "output_tokens": 100},
        "output": [{"type": "message", "content": [{"type": "output_text", "text": reply}]}],
    }).encode())


def test_budget_reserves_before_provider_and_reconciles(tmp_path):
    ledger = tmp_path / "spend.json"

    def transport(req, timeout):
        assert json.loads(ledger.read_bytes())["2026-12"] > 500_000
        body = json.loads(req.data)
        assert body["model"] == MODEL and not body["store"]
        assert "tools" not in body and body["service_tier"] == "default"
        return fake_response()

    assert model_select(CONTEXT, "fixture", ledger, MOMENT, transport) == (
        "roles", "test-response", 80_000)


def test_cap_and_month_boundary_prevent_network(tmp_path):
    ledger = tmp_path / "spend.json"
    save(ledger, {"2026-12": CAP - 100})
    with pytest.raises(RuntimeError, match="Monthly API budget"):
        model_select(CONTEXT, "fixture", ledger, MOMENT, lambda *_a, **_kw: pytest.fail("Network"))
    with pytest.raises(RuntimeError, match="month boundary"):
        model_select(CONTEXT, "fixture", ledger, MOMENT.replace(day=31, hour=23, minute=59),
                     lambda *_a, **_kw: pytest.fail("Network"))


def test_uncertain_failure_retains_reservation(tmp_path):
    ledger = tmp_path / "spend.json"

    def transport(*args, **kwargs):
        raise TimeoutError()

    with pytest.raises(TimeoutError):
        model_select(CONTEXT, "fixture", ledger, MOMENT, transport)
    assert json.loads(ledger.read_bytes())["2026-12"] > 0


def test_invalid_reply_cannot_command_job(tmp_path):
    with pytest.raises(RuntimeError, match="available probe"):
        model_select(CONTEXT, "fixture", tmp_path / "s", MOMENT,
                     lambda *_a, **_kw: fake_response("<script>fail</script>"))


def test_same_name_different_role_is_not_overlap():
    fixture = {"places": [
        {"id": "8253955", "name": "Tiryns", "actions": {"foundation": ["a"], "rule": ["b"]}},
        {"id": "8228853", "name": "Argos", "actions": {"rule": ["a", "b"]}},
    ]}
    assert "1 shared links out of 2 and 2" in run_probe(fixture, "roles")[0]


def test_report_escapes_and_does_not_publish_model_output():
    b = render([{"probe": "roles", "date": "2026-12-07", "findings": ["<test>"],
                 "model_response": "never render this"}])
    assert b"&lt;test&gt;" in b
    assert b"never render this" not in b
