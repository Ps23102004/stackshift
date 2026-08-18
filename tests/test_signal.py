from __future__ import annotations

import json
import time
from datetime import date
from unittest.mock import patch

import pytest

from stackshift import signal


# --- windows ---------------------------------------------------------------


def test_windows_are_two_adjacent_182_day_spans():
    win = signal.windows(date(2026, 8, 18))
    assert win == {
        "recent": {"start": "2026-02-18", "end": "2026-08-18"},
        "prior": {"start": "2025-08-20", "end": "2026-02-17"},
    }


# --- the metric ------------------------------------------------------------


def test_share_is_the_slice_and_guards_a_zero_total():
    assert signal.share(25, 100) == 0.25
    assert signal.share(0, 0) == 0.0


def test_delta_pp_is_percentage_points():
    assert signal.delta_pp(0.25, 0.20) == pytest.approx(5.0)
    assert signal.delta_pp(0.20, 0.25) == pytest.approx(-5.0)


def test_pct_change_is_relative_and_none_when_prior_is_zero():
    assert signal.pct_change(0.21, 0.20) == pytest.approx(0.05)
    assert signal.pct_change(0.0, 0.20) == pytest.approx(-1.0)
    assert signal.pct_change(0.10, 0.0) is None


@pytest.mark.parametrize(
    "change,expected",
    [
        (0.051, "growing"),
        (0.05, "growing"),  # threshold is inclusive
        (0.0499, "flat"),
        (0.0, "flat"),
        (-0.0499, "flat"),
        (-0.05, "declining"),  # threshold is inclusive
        (-0.051, "declining"),
    ],
)
def test_verdict_thresholds(change, expected):
    assert signal.verdict(change, recent_count=10) == expected


def test_verdict_falls_back_to_recent_count_when_prior_share_is_zero():
    assert signal.verdict(None, recent_count=7) == "growing"
    assert signal.verdict(None, recent_count=0) == "flat"


def test_language_row_shape_and_zero_prior_fallback():
    row = signal.language_row("Zig", recent_count=10, prior_count=0, recent_total=1000, prior_total=1000)
    assert row == {
        "name": "Zig",
        "recent_count": 10,
        "prior_count": 0,
        "recent_share": 0.01,
        "prior_share": 0.0,
        "delta_pp": pytest.approx(1.0),
        "pct_change": None,
        "verdict": "growing",
    }


def test_language_row_declining():
    row = signal.language_row("Ruby", recent_count=80, prior_count=100, recent_total=1000, prior_total=1000)
    assert row["pct_change"] == pytest.approx(-0.2)
    assert row["delta_pp"] == pytest.approx(-2.0)
    assert row["verdict"] == "declining"


# --- cache -----------------------------------------------------------------


@pytest.fixture
def cache_path(tmp_path, monkeypatch):
    """Point the cache at tmp_path so the real ~/.stackshift is never touched."""
    path = tmp_path / "cache.json"
    monkeypatch.setattr(signal, "CACHE_PATH", path)
    return path


def test_cache_write_then_read_skips_the_network(cache_path):
    window = {"start": "2026-02-18", "end": "2026-08-18"}
    cache = {}
    with patch("stackshift.signal.count_repos", return_value=42) as fetch:
        assert signal._count(cache, "Rust", window, refresh=False, token="t")[0] == 42
        assert signal._count(cache, "Rust", window, refresh=False, token="t")[0] == 42
    assert fetch.call_count == 1
    assert cache["Rust|2026-02-18|2026-08-18"]["total_count"] == 42


def test_cache_key_uses_empty_string_for_the_denominator(cache_path):
    cache = {}
    with patch("stackshift.signal.count_repos", return_value=9):
        signal._count(cache, None, {"start": "a", "end": "b"}, refresh=False, token=None)
    assert list(cache) == ["|a|b"]


def test_expired_cache_entry_is_refetched(cache_path):
    window = {"start": "a", "end": "b"}
    cache = {"Rust|a|b": {"total_count": 1, "fetched_at": time.time() - signal.CACHE_TTL_SECONDS - 1}}
    with patch("stackshift.signal.count_repos", return_value=2) as fetch:
        assert signal._count(cache, "Rust", window, refresh=False, token=None)[0] == 2
    assert fetch.call_count == 1


def test_refresh_bypasses_a_fresh_cache_entry_and_rewrites_it(cache_path):
    window = {"start": "a", "end": "b"}
    cache = {"Rust|a|b": {"total_count": 1, "fetched_at": time.time()}}
    with patch("stackshift.signal.count_repos", return_value=2) as fetch:
        assert signal._count(cache, "Rust", window, refresh=True, token=None)[0] == 2
    assert fetch.call_count == 1
    assert cache["Rust|a|b"]["total_count"] == 2


def test_build_board_shape_then_zero_network_calls_when_cached(cache_path):
    with patch("stackshift.signal.count_repos", return_value=100) as fetch, \
            patch("stackshift.signal.resolve_token", return_value="t"):
        board = signal.build_board()
        cold_calls = fetch.call_count
        signal.build_board()
        warm_calls = fetch.call_count - cold_calls

    assert cold_calls == 2 + 2 * len(signal.LANGUAGES)  # 2 denominators + 20 langs x 2 windows
    assert warm_calls == 0
    assert set(board) == {"fetched_at", "windows", "languages"}
    assert [row["name"] for row in board["languages"]] == signal.LANGUAGES
    assert set(board["languages"][0]) == {
        "name", "recent_count", "prior_count", "recent_share",
        "prior_share", "delta_pp", "pct_change", "verdict",
    }
    assert json.loads(cache_path.read_text())["|" + board["windows"]["recent"]["start"] + "|" + board["windows"]["recent"]["end"]]["total_count"] == 100


def test_check_language_returns_one_row(cache_path):
    with patch("stackshift.signal.count_repos", side_effect=[1000, 1000, 200, 100]), \
            patch("stackshift.signal.resolve_token", return_value="t"):
        row = signal.check_language("Rust")

    assert row["name"] == "Rust"
    assert row["recent_share"] == pytest.approx(0.2)
    assert row["prior_share"] == pytest.approx(0.1)
    assert row["verdict"] == "growing"
