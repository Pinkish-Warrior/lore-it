"""How the pipeline calls Claude and reads the reply.

Uses the real pinned Anthropic SDK against a fake HTTP transport, so these
tests check the exact request sent (structured outputs, token budget) and how
real response shapes are parsed. The embedding model and ChromaDB are stubbed.
"""

import importlib
import json
import os
import sys
import types
from unittest import mock

os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-not-used")

import httpx  # noqa: E402
import pytest  # noqa: E402
from anthropic import Anthropic  # noqa: E402

ESCALATION = {
    "complexity": "high",
    "recommendation": "escalate-urgent",
    "reason": "Repeated lockouts after a reset suggest an attack.",
    "escalation_note": "User re-locks within minutes of reset. Needs L2 + security.",
    "capture_before_escalating": ["User UPN", "Time of first lockout"],
}


def message(content, stop_reason="end_turn", output_tokens=200):
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-5",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 500, "output_tokens": output_tokens},
    }


# What Sonnet 5 actually sends: an empty (omitted) thinking block, then the JSON.
THINKING_THEN_JSON = message(
    [
        {"type": "thinking", "thinking": "", "signature": "sig"},
        {"type": "text", "text": json.dumps(ESCALATION)},
    ]
)


@pytest.fixture
def claude():
    """rag.pipeline with a real SDK client whose HTTP calls go to a fake API."""
    sent = []
    replies = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return httpx.Response(200, json=replies.pop(0))

    stubs = {
        "rag.embedder": types.SimpleNamespace(embed_one=lambda text: [0.0] * 384),
        "rag.chroma_client": types.SimpleNamespace(
            get_collection=lambda: None, decode_metadata=lambda meta: meta
        ),
    }
    with mock.patch.dict(sys.modules, stubs):
        sys.modules.pop("rag.pipeline", None)
        pipeline = importlib.import_module("rag.pipeline")
        pipeline._anthropic = Anthropic(
            api_key="test", http_client=httpx.Client(transport=httpx.MockTransport(handler))
        )
        yield types.SimpleNamespace(pipeline=pipeline, sent=sent, replies=replies)
        sys.modules.pop("rag.pipeline", None)


def test_requests_structured_output_with_room_for_thinking(claude):
    claude.replies.append(THINKING_THEN_JSON)

    claude.pipeline.escalate_ticket("Account keeps re-locking", ["Reset password"])

    body = claude.sent[0]
    assert body["model"] == "claude-sonnet-5"
    assert body["max_tokens"] >= 4096
    fmt = body["output_config"]["format"]
    assert fmt["type"] == "json_schema"
    assert set(fmt["schema"]["required"]) == set(ESCALATION)


def test_reads_json_that_follows_an_empty_thinking_block(claude):
    claude.replies.append(THINKING_THEN_JSON)

    assert claude.pipeline.escalate_ticket("Account keeps re-locking", []) == ESCALATION


def test_a_reply_cut_off_by_max_tokens_raises_a_clear_error(claude):
    truncated = message(
        [{"type": "text", "text": '{"complexity": "high", "recommendation": "esc'}],
        stop_reason="max_tokens",
        output_tokens=4096,
    )
    claude.replies.append(truncated)

    with pytest.raises(claude.pipeline.ClaudeOutputError, match="max_tokens"):
        claude.pipeline.escalate_ticket("Account keeps re-locking", [])


def test_enum_values_are_normalised_to_lower_case(claude):
    shouty = dict(ESCALATION, complexity="High", recommendation="Escalate-Urgent")
    claude.replies.append(message([{"type": "text", "text": json.dumps(shouty)}]))

    result = claude.pipeline.escalate_ticket("Account keeps re-locking", [])

    assert result["complexity"] == "high"
    assert result["recommendation"] == "escalate-urgent"


def test_translate_and_troubleshoot_send_their_own_schemas(claude):
    claude.replies.append(
        message([{"type": "text", "text": json.dumps({"plain_text": "Sign in again.", "tone_used": "brief"})}])
    )
    claude.pipeline.translate_text("Kerberos ticket expired.", "brief")

    claude.pipeline.retrieve = lambda query, platform="windows": []
    claude.replies.append(
        message(
            [
                {
                    "type": "text",
                    "text": json.dumps(
                        {"answer": "Not covered.", "steps": [], "escalate_if": [], "confidence": "low"}
                    ),
                }
            ]
        )
    )
    result = claude.pipeline.answer_query("Printer is on fire")

    translate_schema = claude.sent[0]["output_config"]["format"]["schema"]
    troubleshoot_schema = claude.sent[1]["output_config"]["format"]["schema"]
    assert set(translate_schema["required"]) == {"plain_text", "tone_used"}
    assert "confidence" in troubleshoot_schema["required"]
    assert "note" not in troubleshoot_schema["required"]  # optional in the prompt
    assert result["sources"] == [] and result["confidence"] == "low"
