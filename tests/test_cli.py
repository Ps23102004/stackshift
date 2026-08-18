from __future__ import annotations

import json
from unittest.mock import patch

from typer.testing import CliRunner

from stackshift.cli import app

runner = CliRunner()


def _row(name: str, recent_count: int, delta: float, verdict: str) -> dict:
    return {
        "name": name,
        "recent_count": recent_count,
        "prior_count": 100,
        "recent_share": 0.25,
        "prior_share": 0.20,
        "delta_pp": delta,
        "pct_change": 0.25,
        "verdict": verdict,
    }


def _board() -> dict:
    return {
        "fetched_at": "2026-08-18T12:00:00+00:00",
        "windows": {
            "recent": {"start": "2026-02-18", "end": "2026-08-18"},
            "prior": {"start": "2025-08-20", "end": "2026-02-17"},
        },
        "languages": [_row("Rust", 200, 5.0, "growing"), _row("Ruby", 900, -5.0, "declining")],
    }


def test_board_prints_a_table_with_the_windows_footer():
    with patch("stackshift.signal.build_board", return_value=_board()) as build:
        result = runner.invoke(app, ["board"])

    assert result.exit_code == 0
    assert build.call_args.kwargs == {"refresh": False}
    assert "Rust" in result.stdout and "Ruby" in result.stdout
    assert "growing" in result.stdout and "declining" in result.stdout
    assert "2026-02-18" in result.stdout


def test_board_json_emits_the_board_payload():
    with patch("stackshift.signal.build_board", return_value=_board()):
        result = runner.invoke(app, ["board", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["windows"]["recent"]["end"] == "2026-08-18"
    assert [row["name"] for row in payload["languages"]] == ["Rust", "Ruby"]


def test_board_refresh_is_passed_through():
    with patch("stackshift.signal.build_board", return_value=_board()) as build:
        result = runner.invoke(app, ["board", "--refresh"])

    assert result.exit_code == 0
    assert build.call_args.kwargs == {"refresh": True}


def test_board_sort_volume_puts_the_biggest_first():
    with patch("stackshift.signal.build_board", return_value=_board()):
        result = runner.invoke(app, ["board", "--sort", "volume"])

    assert result.exit_code == 0
    assert result.stdout.index("Ruby") < result.stdout.index("Rust")


def test_board_sort_delta_puts_the_fastest_grower_first():
    with patch("stackshift.signal.build_board", return_value=_board()):
        result = runner.invoke(app, ["board", "--sort", "delta"])

    assert result.exit_code == 0
    assert result.stdout.index("Rust") < result.stdout.index("Ruby")


def test_board_rejects_an_unknown_sort():
    with patch("stackshift.signal.build_board", return_value=_board()) as build:
        result = runner.invoke(app, ["board", "--sort", "sideways"])

    assert result.exit_code == 1
    assert build.call_count == 0


def test_check_prints_one_row():
    with patch("stackshift.signal.check_language", return_value=_row("Rust", 200, 5.0, "growing")) as check:
        result = runner.invoke(app, ["check", "Rust"])

    assert result.exit_code == 0
    assert check.call_args.args == ("Rust",)
    assert check.call_args.kwargs == {"refresh": False}
    assert "Rust" in result.stdout and "growing" in result.stdout


def test_check_json_emits_the_language_row():
    with patch("stackshift.signal.check_language", return_value=_row("Jupyter Notebook", 10, -0.5, "flat")):
        result = runner.invoke(app, ["check", "Jupyter Notebook", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["name"] == "Jupyter Notebook"
    assert payload["verdict"] == "flat"


def test_board_reports_an_upstream_failure_and_exits_1():
    from stackshift.github_client import StackShiftError

    with patch("stackshift.signal.build_board", side_effect=StackShiftError("rate limited")):
        result = runner.invoke(app, ["board"])

    assert result.exit_code == 1
