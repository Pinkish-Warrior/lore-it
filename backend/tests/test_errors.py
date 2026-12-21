"""Pipeline failures must not leak upstream details to the caller (fixture in conftest.py)."""

import logging

import pytest

LEAKY = (
    "Error code: 401 - {'type': 'error', 'error': {'type': 'authentication_error', "
    "'message': 'invalid x-api-key'}, 'request_id': 'req_test123'}"
)


@pytest.mark.parametrize("path", ["/api/query", "/api/escalate", "/api/translate"])
def test_upstream_failure_returns_a_generic_502(api, path, caplog):
    api.state.failure = RuntimeError(LEAKY)

    with caplog.at_level(logging.ERROR, logger="lore.api"):
        response = api.client.post(path, json=api.payloads[path])

    assert response.status_code == 502
    assert response.json() == {
        "error": "Lore-IT couldn't get an answer right now. Please try again in a moment.",
        "code": "HTTP_502",
    }
    for secret_ish in ("x-api-key", "req_test123", "401", "authentication_error"):
        assert secret_ish not in response.text
    # ...but the detail is still in the server log for debugging
    assert "req_test123" in caplog.text
