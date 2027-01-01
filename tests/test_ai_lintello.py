"""The Lintello backend: free AI providers through the task queue on the LAN (or the bridge)."""

import io
import json
import urllib.error

import ai
import pytest


@pytest.fixture()
def lintello(monkeypatch):
    """Fake Lintello: records requests, answers from `replies` (method + path -> body or error)."""
    calls = []
    replies = {
        "POST /tasks": {"task_id": "tsk_1", "status": "queued"},
        "GET /tasks/tsk_1": {"task_id": "tsk_1", "status": "done", "result": {"text": " A fine week. "}},
        "POST /tasks/tsk_1/ack": {},
        "DELETE /tasks/tsk_1": {},
    }

    def urlopen(req, timeout=None):
        body = json.loads(req.data) if req.data else None
        path = req.full_url.removeprefix("http://lintello.test/api/v1")
        calls.append((f"{req.get_method()} {path}", body, dict(req.header_items())))
        reply = replies[f"{req.get_method()} {path}"]
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(json.dumps(reply).encode())

    monkeypatch.setattr(ai.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ai.time, "sleep", lambda s: None)
    monkeypatch.setattr(ai, "LINTELLO_URL", "http://lintello.test")
    monkeypatch.setattr(ai, "LINTELLO_KEY", "")
    monkeypatch.setattr(ai, "LINTELLO_DATA", "no_training")
    monkeypatch.setattr(ai, "AI_BACKEND", "lintello")
    monkeypatch.setattr(ai, "CF_ACCOUNT_ID", "")
    monkeypatch.setattr(ai, "HETZNER_API_KEY", "")
    return calls, replies


def test_answer_is_returned_and_then_deleted_at_lintello(lintello):
    calls, _ = lintello
    assert ai.ai_complete("Summarise", max_tokens=300) == "A fine week."
    assert [c[0] for c in calls] == ["POST /tasks", "GET /tasks/tsk_1", "POST /tasks/tsk_1/ack"]
    task = calls[0][1]
    assert task["prompt"] == "Summarise"
    assert task["mode"] == "interactive"
    assert task["output"]["max_tokens"] == 300


def test_coachee_data_only_goes_to_providers_that_do_not_train_on_it(lintello):
    calls, _ = lintello
    ai.ai_complete("Profile")
    assert calls[0][1]["data"] == "no_training"


def test_bridge_key_is_sent_only_when_configured(lintello, monkeypatch):
    calls, _ = lintello
    ai.ai_complete("x")
    assert "X-proxy-key" not in calls[0][2]
    monkeypatch.setattr(ai, "LINTELLO_KEY", "k")
    ai.ai_complete("x")
    assert all(c[2]["X-proxy-key"] == "k" for c in calls[3:])


def test_failed_task_is_reported_as_an_ai_error(lintello):
    _, replies = lintello
    replies["GET /tasks/tsk_1"] = {"status": "failed", "error": {"code": "provider_error", "message": "boom"}}
    assert ai.ai_complete("x").startswith("[AI")


def test_no_answer_in_time_cancels_the_task(lintello, monkeypatch):
    calls, replies = lintello
    replies["GET /tasks/tsk_1"] = {"status": "queued"}
    monkeypatch.setattr(ai, "LINTELLO_TIMEOUT", 0)
    assert ai.ai_complete("x").startswith("[AI")
    assert calls[-1][0] == "DELETE /tasks/tsk_1"


def test_falls_back_to_cloudflare_when_lintello_is_unreachable(lintello, monkeypatch):
    _, replies = lintello
    replies["POST /tasks"] = urllib.error.URLError("refused")
    assert ai.ai_complete("x").startswith("[AI")
    monkeypatch.setattr(ai, "CF_ACCOUNT_ID", "a")
    monkeypatch.setattr(ai, "CF_API_TOKEN", "t")
    monkeypatch.setattr(ai, "_cf_ai_complete", lambda prompt, max_tokens: "from cloudflare")
    assert ai.ai_complete("x") == "from cloudflare"


def test_coach_text_analyzer_uses_the_configured_backend(client, lintello):
    client.post("/login", data={"username": "ecb", "password": "test-admin-pw"})
    client.post(
        "/admin/coach/add",
        data={"username": "coachA", "password": "pass123", "name": "Coach A", "timezone": "UTC"},
    )
    client.get("/logout")
    client.post("/login", data={"username": "coachA", "password": "pass123"})
    resp = client.post("/coach/analyze", json={"text": "I slept well and finished my tasks."})
    assert resp.get_json() == {"result": "A fine week."}
