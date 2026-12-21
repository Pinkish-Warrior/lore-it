"""Rate limiting on the Claude-backed endpoints (fixture in conftest.py)."""

import pytest

PATHS = ["/api/query", "/api/escalate", "/api/translate"]


def post(api, path, ip="203.0.113.7", forwarded=None):
    headers = {"X-Forwarded-For": forwarded or ip}
    return api.client.post(path, json=api.payloads[path], headers=headers)


@pytest.mark.parametrize("path", PATHS)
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
    for path in PATHS:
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
