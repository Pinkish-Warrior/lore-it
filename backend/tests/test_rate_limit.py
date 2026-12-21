"""Rate limiting on the Claude-backed endpoints.

The RAG pipeline is replaced with a stub, so these tests load no embedding
model, open no ChromaDB and make no Claude API calls: they exercise the real
routers and the real limiter only.
"""

import importlib
import os
import sys
import types
from unittest import mock

os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-not-used")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


class FakeClock:
    def __init__(self):
        self.now = 1_000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


PAYLOADS = {
    "/api/query": {"query": "User can't log in to Microsoft 365"},
    "/api/escalate": {"description": "User locked out of Azure AD again"},
    "/api/translate": {"technical_text": "Your Kerberos ticket expired."},
}


@pytest.fixture
def api():
    """A FastAPI app with the real Troubleshoot/Escalate/Translate/Scenarios
    routers, a stubbed pipeline that records calls, and a fake clock."""
    calls = []
    pipeline = types.ModuleType("rag.pipeline")
    pipeline.answer_query = lambda query, platform="windows": calls.append("query") or {
        "answer": "Reset the password.",
        "steps": ["Check the account in Entra ID"],
        "escalate_if": [],
        "sources": [],
        "confidence": "high",
    }
    pipeline.escalate_ticket = lambda description, steps_tried: calls.append("escalate") or {
        "complexity": "low",
        "recommendation": "resolve",
        "reason": "Common lockout.",
        "escalation_note": "",
        "capture_before_escalating": [],
    }
    pipeline.translate_text = lambda technical_text, tone: calls.append("translate") or {
        "plain_text": "Please sign in again.",
        "tone_used": tone,
    }
    scenarios = types.ModuleType("rag.scenarios")
    scenarios.list_scenarios = lambda: []
    scenarios.get_scenario = lambda scenario_id: None

    stubs = {"rag.pipeline": pipeline, "rag.scenarios": scenarios}
    with mock.patch.dict(sys.modules, stubs):
        for name in [
            m for m in sys.modules if m.startswith("api.routes.") or m in ("api.rate_limit", "main")
        ]:
            del sys.modules[name]
        rate_limit = importlib.import_module("api.rate_limit")
        app = importlib.import_module("main").app  # the real app, with its error handlers

        limiter = rate_limit.claude_rate_limit
        clock = FakeClock()
        limiter.per_ip._clock = clock
        limiter.global_daily._clock = clock
        limiter.per_ip.limit = 3
        limiter.global_daily.limit = 1_000

        yield types.SimpleNamespace(
            client=TestClient(app), limiter=limiter, clock=clock, calls=calls
        )

        limiter.reset()


def post(api, path, ip="203.0.113.7", forwarded=None):
    headers = {"X-Forwarded-For": forwarded or ip}
    return api.client.post(path, json=PAYLOADS[path], headers=headers)


@pytest.mark.parametrize("path", list(PAYLOADS))
def test_each_claude_endpoint_refuses_after_the_per_ip_limit(api, path):
    for _ in range(3):
        assert post(api, path).status_code == 200

    blocked = post(api, path)

    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) == 3600
    assert blocked.json() == {
        "error": "Too many requests from your network. Please try again later.",
        "code": "HTTP_429",
    }
    assert len(api.calls) == 3  # the fourth request never reached Claude


def test_limit_is_shared_across_the_three_endpoints(api):
    for path in PAYLOADS:
        assert post(api, path).status_code == 200

    assert post(api, "/api/query").status_code == 429


def test_each_ip_has_its_own_allowance(api):
    for _ in range(3):
        post(api, "/api/query", ip="203.0.113.7")

    assert post(api, "/api/query", ip="198.51.100.23").status_code == 200


def test_spoofed_x_forwarded_for_entries_dont_reset_the_count(api):
    # Railway appends the real address last; earlier entries are client-supplied.
    for i in range(3):
        assert post(api, "/api/query", forwarded=f"10.0.0.{i}, 203.0.113.7").status_code == 200

    assert post(api, "/api/query", forwarded="10.0.0.99, 203.0.113.7").status_code == 429


def test_allowance_comes_back_after_an_hour(api):
    for _ in range(3):
        post(api, "/api/query")
    assert post(api, "/api/query").status_code == 429

    api.clock.advance(3600)

    assert post(api, "/api/query").status_code == 200


def test_global_daily_cap_holds_even_across_many_ips(api):
    api.limiter.global_daily.limit = 5

    statuses = [post(api, "/api/query", ip=f"198.51.100.{i}").status_code for i in range(6)]

    assert statuses == [200] * 5 + [429]
    assert len(api.calls) == 5


def test_global_cap_resets_the_next_day(api):
    api.limiter.global_daily.limit = 1
    post(api, "/api/query", ip="198.51.100.1")
    assert post(api, "/api/query", ip="198.51.100.2").status_code == 429

    api.clock.advance(86400)

    assert post(api, "/api/query", ip="198.51.100.2").status_code == 200


def test_scenarios_and_health_are_not_rate_limited(api):
    for _ in range(10):
        assert api.client.get("/api/scenarios").status_code == 200
        assert api.client.get("/health").status_code == 200
