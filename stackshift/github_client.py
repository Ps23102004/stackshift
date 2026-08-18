"""Count public repos created in a date window, via GitHub's search API.

The search endpoint is the tightest-rate-limited thing GitHub exposes: 30
requests/minute authenticated, 10 unauthenticated, reset per minute. So every
response's real X-RateLimit-* headers decide how long to wait before the *next*
call — no blind fixed sleep.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time

import requests

SEARCH_URL = "https://api.github.com/search/repositories"

# Floor between calls when the headers say we still have budget: 30/min
# authenticated, 10/min unauthenticated, with a little headroom.
MIN_INTERVAL_AUTHENTICATED = 2.1
MIN_INTERVAL_ANONYMOUS = 6.5

# Search resets are per-minute, so nothing legitimate ever needs a longer wait
# than this — caps a bad/misparsed X-RateLimit-Reset instead of sleeping for
# however long the difference between a bogus timestamp and the local clock is.
MAX_PACE_DELAY = 90.0

_next_allowed_at = 0.0
_warned_about_token = False
# Guards _next_allowed_at across threads: stackshift serve runs a threaded
# HTTP server, and pace-then-request-then-reschedule must happen as one step
# or two threads can both wake at the same deadline and both fire.
_pace_lock = threading.Lock()


class StackShiftError(RuntimeError):
    """An upstream GitHub failure, with a message a human can act on."""


def resolve_token() -> str | None:
    """$GITHUB_TOKEN, else `gh auth token`, else None (unauthenticated)."""
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    try:
        result = subprocess.run(
            ["gh", "auth", "token"], capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


def _warn_once_about_token() -> None:
    global _warned_about_token
    if not _warned_about_token:
        _warned_about_token = True
        print(
            "stackshift: no GitHub token found (set GITHUB_TOKEN or run `gh auth login`); "
            "falling back to the 10 requests/minute unauthenticated limit.",
            file=sys.stderr,
        )


def _header_int(headers, name: str) -> int | None:
    try:
        return int(headers.get(name))
    except (AttributeError, TypeError, ValueError):
        return None


def _pace() -> None:
    """Sleep until the budget the last response reported allows another call."""
    wait = _next_allowed_at - time.monotonic()
    if wait > 0:
        time.sleep(wait)


def _schedule_next(headers, token: str | None) -> None:
    global _next_allowed_at
    floor = MIN_INTERVAL_AUTHENTICATED if token else MIN_INTERVAL_ANONYMOUS
    remaining = _header_int(headers, "X-RateLimit-Remaining")
    reset = _header_int(headers, "X-RateLimit-Reset")
    retry_after = _header_int(headers, "Retry-After")
    delay = floor
    if retry_after is not None:
        # Secondary (abuse) rate limit — GitHub says exactly how long to wait.
        delay = max(retry_after, floor)
    elif remaining is not None and remaining <= 0 and reset is not None:
        # Primary budget is spent — the only thing that helps is the reset.
        delay = max(reset - time.time() + 1.0, floor)
    _next_allowed_at = time.monotonic() + min(delay, MAX_PACE_DELAY)


def _rate_limit_message(response, token: str | None) -> str:
    """A 403/429 is usually rate limiting, but also covers bad/revoked tokens
    and abuse-detection — tell the two apart instead of always blaming the token."""
    if _header_int(response.headers, "Retry-After") is not None:
        return "GitHub API secondary rate limit hit — slow down and retry shortly."
    remaining = _header_int(response.headers, "X-RateLimit-Remaining")
    if remaining == 0:
        return "GitHub API rate limit exceeded, set GITHUB_TOKEN" if not token else (
            "GitHub API rate limit exceeded even with a token — try again after the reset."
        )
    try:
        detail = response.json().get("message")
    except ValueError:
        detail = None
    return f"GitHub API rejected the request (HTTP {response.status_code}): {detail or response.text[:200]}"


def build_query(language: str | None, window_start: str, window_end: str) -> str:
    """The `q` value, unencoded — requests handles the escaping."""
    created = f"created:{window_start}..{window_end}"
    if not language:
        return created
    # Multi-word languages ("Jupyter Notebook") must be quoted for GitHub.
    name = f'"{language}"' if " " in language else language
    return f"language:{name} {created}"


def count_repos(
    language: str | None,
    window_start: str,
    window_end: str,
    *,
    token: str | None = None,
) -> int:
    """How many public repos of `language` were created in [start, end]."""
    if token is None:
        token = resolve_token()
    if not token:
        _warn_once_about_token()

    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"token {token}"

    with _pace_lock:
        _pace()
        try:
            response = requests.get(
                SEARCH_URL,
                headers=headers,
                params={"q": build_query(language, window_start, window_end), "per_page": 1},
                timeout=15,
            )
        except requests.RequestException as exc:
            raise StackShiftError(f"GitHub search request failed: {exc}") from exc

        _schedule_next(response.headers, token)

    if response.status_code in (403, 429):
        raise StackShiftError(_rate_limit_message(response, token))
    if response.status_code != 200:
        raise StackShiftError(f"GitHub search returned HTTP {response.status_code}")

    try:
        return int(response.json()["total_count"])
    except (ValueError, TypeError, KeyError) as exc:
        raise StackShiftError("GitHub search returned no total_count") from exc
