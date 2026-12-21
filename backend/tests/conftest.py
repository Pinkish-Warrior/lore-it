"""Shared fixture: the real FastAPI app with the RAG pipeline stubbed out.

The stubs load no embedding model, open no ChromaDB and make no Claude API
calls, so tests exercise the real routers, limiter and error handling only.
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
    state = types.SimpleNamespace(failure=None)  # set to an exception to make the stub raise

    def stub(name, result):
        def call(*args, **kwargs):
            calls.append(name)
            if state.failure is not None:
                raise state.failure
            return result(*args, **kwargs)

        return call

    pipeline = types.ModuleType("rag.pipeline")
    pipeline.answer_query = stub(
        "query",
        lambda query, platform="windows": {
            "answer": "Reset the password.",
            "steps": ["Check the account in Entra ID"],
            "escalate_if": [],
            "sources": [],
            "confidence": "high",
        },
    )
    pipeline.escalate_ticket = stub(
        "escalate",
        lambda description, steps_tried: {
            "complexity": "low",
            "recommendation": "resolve",
            "reason": "Common lockout.",
            "escalation_note": "",
            "capture_before_escalating": [],
        },
    )
    pipeline.translate_text = stub(
        "translate",
        lambda technical_text, tone: {"plain_text": "Please sign in again.", "tone_used": tone},
    )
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
            client=TestClient(app),
            limiter=limiter,
            clock=clock,
            calls=calls,
            state=state,
            payloads=PAYLOADS,
        )

        limiter.reset()
