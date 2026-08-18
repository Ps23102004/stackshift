"""The signal itself: two windows, two shares, one verdict. No model involved.

Everything here is arithmetic on counts GitHub reports. The only I/O is the
counts themselves (github_client) and a disk cache so a board costs nothing to
re-read.
"""

from __future__ import annotations

import json
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from stackshift.github_client import StackShiftError, count_repos, resolve_token

# Order matters — this is the default board display order.
LANGUAGES = [
    "Python",
    "JavaScript",
    "TypeScript",
    "Java",
    "C",
    "C++",
    "C#",
    "Go",
    "Rust",
    "Ruby",
    "PHP",
    "Swift",
    "Kotlin",
    "Dart",
    "Scala",
    "Elixir",
    "Zig",
    "Lua",
    "Shell",
    "Jupyter Notebook",
]

WINDOW_DAYS = 182
GROWTH_THRESHOLD = 0.05  # ±5% relative change in share
CACHE_PATH = Path.home() / ".stackshift" / "cache.json"
CACHE_TTL_SECONDS = 604800  # 7 days


# --- windows ---------------------------------------------------------------


def windows(today: date | None = None) -> dict:
    """The trailing 182 days and the 182 days immediately before them.

    GitHub's `created:a..b` is inclusive on both ends, so a 182-day window
    spans `today - 181` to `today`.
    """
    today = today or date.today()
    recent_start = today - timedelta(days=WINDOW_DAYS - 1)
    prior_end = recent_start - timedelta(days=1)
    prior_start = prior_end - timedelta(days=WINDOW_DAYS - 1)
    return {
        "recent": {"start": recent_start.isoformat(), "end": today.isoformat()},
        "prior": {"start": prior_start.isoformat(), "end": prior_end.isoformat()},
    }


# --- the metric ------------------------------------------------------------


def share(count: int, total: int) -> float:
    """This language's slice of all new repos in the window."""
    return count / total if total else 0.0


def delta_pp(recent_share: float, prior_share: float) -> float:
    """Change in share, in percentage points."""
    return (recent_share - prior_share) * 100


def pct_change(recent_share: float, prior_share: float) -> float | None:
    """Relative change in share. None when the prior share was zero."""
    if prior_share == 0:
        return None
    return recent_share / prior_share - 1


def verdict(change: float | None, recent_count: int) -> str:
    if change is None:
        # No prior share to compare against: anything at all is growth.
        return "growing" if recent_count > 0 else "flat"
    if change >= GROWTH_THRESHOLD:
        return "growing"
    if change <= -GROWTH_THRESHOLD:
        return "declining"
    return "flat"


def language_row(name: str, recent_count: int, prior_count: int, recent_total: int, prior_total: int) -> dict:
    recent_share = share(recent_count, recent_total)
    prior_share = share(prior_count, prior_total)
    change = pct_change(recent_share, prior_share)
    return {
        "name": name,
        "recent_count": recent_count,
        "prior_count": prior_count,
        "recent_share": recent_share,
        "prior_share": prior_share,
        "delta_pp": delta_pp(recent_share, prior_share),
        "pct_change": change,
        "verdict": verdict(change, recent_count),
    }


# --- cache -----------------------------------------------------------------


# ponytail: two concurrent build_board() calls each hold their own in-memory
# cache snapshot, so the second writer's file overwrites entries the first
# fetched (a lost update, not corruption — the atomic write above only stops
# torn reads). github_client's pacing lock already prevents them from doubling
# up on GitHub requests; a real read-modify-write lock on the file is the
# upgrade if concurrent `stackshift board`/`serve` calls turn out to matter.
def _load_cache() -> dict:
    try:
        cache = json.loads(CACHE_PATH.read_text())
    except (OSError, ValueError):
        return {}
    return cache if isinstance(cache, dict) else {}


def _save_cache(cache: dict) -> None:
    try:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        # Write-then-rename: `stackshift serve`'s threaded server can run two
        # board builds at once, and an in-place write leaves a reader with a
        # truncated file mid-write. os.replace() is atomic on POSIX and Windows.
        tmp_path = CACHE_PATH.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(cache, indent=2))
        tmp_path.replace(CACHE_PATH)
    except OSError:
        pass  # A cache that can't be written is a slow board, not a failure.


def _count(cache: dict, language: str | None, window: dict, refresh: bool, token: str | None) -> tuple[int, float]:
    """Cached `count_repos`. Returns (total_count, when it was fetched)."""
    key = f"{language or ''}|{window['start']}|{window['end']}"
    entry = cache.get(key)
    if not refresh and entry and time.time() - entry["fetched_at"] < CACHE_TTL_SECONDS:
        return entry["total_count"], entry["fetched_at"]
    total = count_repos(language, window["start"], window["end"], token=token)
    cache[key] = {"total_count": total, "fetched_at": time.time()}
    return total, cache[key]["fetched_at"]


def _iso(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()


# --- public API ------------------------------------------------------------


def build_board(refresh: bool = False, token: str | None = None) -> dict:
    """Every curated language, both windows. Up to 42 requests cold, 0 warm."""
    win = windows()
    token = token or resolve_token()
    cache = _load_cache()
    fetched = []
    try:
        recent_total, stamp = _count(cache, None, win["recent"], refresh, token)
        fetched.append(stamp)
        prior_total, stamp = _count(cache, None, win["prior"], refresh, token)
        fetched.append(stamp)

        rows = []
        for name in LANGUAGES:
            recent_count, recent_stamp = _count(cache, name, win["recent"], refresh, token)
            prior_count, prior_stamp = _count(cache, name, win["prior"], refresh, token)
            fetched += [recent_stamp, prior_stamp]
            rows.append(language_row(name, recent_count, prior_count, recent_total, prior_total))
    finally:
        # Persist whatever we did fetch, even if a rate limit cut the run short.
        _save_cache(cache)

    return {"fetched_at": _iso(min(fetched)), "windows": win, "languages": rows}


def check_language(name: str, refresh: bool = False, token: str | None = None) -> dict:
    """One language. Returns exactly one board row (same per-language shape)."""
    win = windows()
    token = token or resolve_token()
    cache = _load_cache()
    try:
        recent_total, _ = _count(cache, None, win["recent"], refresh, token)
        prior_total, _ = _count(cache, None, win["prior"], refresh, token)
        recent_count, _ = _count(cache, name, win["recent"], refresh, token)
        prior_count, _ = _count(cache, name, win["prior"], refresh, token)
    finally:
        _save_cache(cache)

    return language_row(name, recent_count, prior_count, recent_total, prior_total)


__all__ = [
    "LANGUAGES",
    "StackShiftError",
    "build_board",
    "check_language",
    "delta_pp",
    "language_row",
    "pct_change",
    "share",
    "verdict",
    "windows",
]
