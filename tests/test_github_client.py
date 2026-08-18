from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests

from stackshift import github_client
from stackshift.github_client import SEARCH_URL, StackShiftError, build_query, count_repos

FIXTURE = Path(__file__).parent / "fixtures" / "search_repositories_response.json"


def _fake_response(status_code: int, json_body: dict, remaining: int = 29):
    resp = Mock()
    resp.status_code = status_code
    resp.json.return_value = json_body
    resp.text = str(json_body)
    # Rate-limit budget lives in the headers, not the body.
    resp.headers = {
        "X-RateLimit-Limit": "30",
        "X-RateLimit-Remaining": str(remaining),
        "X-RateLimit-Reset": str(int(time.time()) + 60),
    }
    return resp


@pytest.fixture(autouse=True)
def _no_real_sleeping(monkeypatch):
    """Header-driven pacing is real; waiting through it in unit tests is not."""
    monkeypatch.setattr(github_client, "_next_allowed_at", 0.0)
    monkeypatch.setattr(github_client.time, "sleep", lambda _seconds: None)


@patch("stackshift.github_client.requests.get")
def test_count_repos_returns_total_count_from_fixture(mock_get):
    mock_get.return_value = _fake_response(200, json.loads(FIXTURE.read_text()))

    assert count_repos("Rust", "2026-02-18", "2026-08-18", token="tok") == 261818

    assert mock_get.call_args.args == (SEARCH_URL,)
    assert mock_get.call_args.kwargs["params"] == {
        "q": "language:Rust created:2026-02-18..2026-08-18",
        "per_page": 1,
    }
    assert mock_get.call_args.kwargs["headers"]["Authorization"] == "token tok"
    assert mock_get.call_args.kwargs["timeout"] == 15


@patch("stackshift.github_client.requests.get")
def test_count_repos_omits_the_language_qualifier_for_the_denominator(mock_get):
    mock_get.return_value = _fake_response(200, {"total_count": 5})

    assert count_repos(None, "2026-02-18", "2026-08-18", token="tok") == 5
    assert mock_get.call_args.kwargs["params"]["q"] == "created:2026-02-18..2026-08-18"


def test_build_query_quotes_multi_word_languages():
    assert build_query("Jupyter Notebook", "a", "b") == 'language:"Jupyter Notebook" created:a..b'
    assert build_query("C++", "a", "b") == "language:C++ created:a..b"


@patch("stackshift.github_client.requests.get")
def test_unauthenticated_request_sends_no_authorization_header(mock_get):
    mock_get.return_value = _fake_response(200, {"total_count": 1})

    count_repos("Go", "a", "b", token="")

    assert "Authorization" not in mock_get.call_args.kwargs["headers"]


@patch("stackshift.github_client.requests.get")
def test_exhausted_budget_paces_the_next_call_to_the_reset(mock_get):
    mock_get.return_value = _fake_response(200, {"total_count": 1}, remaining=0)

    count_repos("Go", "a", "b", token="tok")

    # The next call is deferred by roughly the full minute until reset, not the floor.
    assert github_client._next_allowed_at - time.monotonic() > github_client.MIN_INTERVAL_AUTHENTICATED


@patch("stackshift.github_client.requests.get")
def test_count_repos_raises_on_403_rate_limit_unauthenticated(mock_get, monkeypatch):
    # token=None would normally fall through to `gh auth token` — force the
    # actually-unauthenticated path so this test doesn't depend on whether the
    # machine running it happens to have `gh` logged in.
    monkeypatch.setattr(github_client, "resolve_token", lambda: None)
    mock_get.return_value = _fake_response(403, {"message": "API rate limit exceeded"}, remaining=0)

    with pytest.raises(StackShiftError, match="GITHUB_TOKEN"):
        count_repos("Rust", "a", "b", token=None)


@patch("stackshift.github_client.requests.get")
def test_count_repos_raises_on_403_rate_limit_authenticated(mock_get):
    # A token is already set — telling the user to set GITHUB_TOKEN would be
    # nonsensical here, the message should say the budget is spent instead.
    mock_get.return_value = _fake_response(403, {"message": "API rate limit exceeded"}, remaining=0)

    with pytest.raises(StackShiftError, match="even with a token"):
        count_repos("Rust", "a", "b", token="tok")


@patch("stackshift.github_client.requests.get")
def test_count_repos_raises_with_retry_after_on_secondary_limit(mock_get):
    resp = _fake_response(403, {"message": "You have exceeded a secondary rate limit"}, remaining=29)
    resp.headers["Retry-After"] = "30"
    mock_get.return_value = resp

    with pytest.raises(StackShiftError, match="secondary rate limit"):
        count_repos("Rust", "a", "b", token="tok")


@patch("stackshift.github_client.requests.get")
def test_count_repos_raises_on_403_bad_token(mock_get):
    # remaining > 0 and no Retry-After — not rate limiting, so the message
    # should surface GitHub's own explanation instead of blaming the budget.
    mock_get.return_value = _fake_response(403, {"message": "Bad credentials"}, remaining=29)

    with pytest.raises(StackShiftError, match="Bad credentials"):
        count_repos("Rust", "a", "b", token="bad-tok")


@patch("stackshift.github_client.requests.get")
def test_count_repos_raises_on_other_non_200(mock_get):
    mock_get.return_value = _fake_response(500, {})

    with pytest.raises(StackShiftError):
        count_repos("Rust", "a", "b", token="tok")


@patch("stackshift.github_client.requests.get", side_effect=requests.RequestException("offline"))
def test_count_repos_raises_on_request_error(mock_get):
    with pytest.raises(StackShiftError):
        count_repos("Rust", "a", "b", token="tok")


@pytest.mark.network
def test_count_repos_live():
    assert count_repos("Rust", "2026-02-18", "2026-08-18") > 0
