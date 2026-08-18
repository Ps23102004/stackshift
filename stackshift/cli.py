"""Command-line interface for StackShift."""

from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from stackshift import signal
from stackshift.github_client import StackShiftError

app = typer.Typer()
console = Console()
error_console = Console(stderr=True)

_VERDICT_STYLE = {"growing": "green", "declining": "red", "flat": "dim"}


def _print_error(exc: Exception) -> None:
    error_console.print(f"[bold red]Error:[/bold red] {exc}")


def _footer(windows: dict, fetched_at: str | None = None) -> Panel:
    recent, prior = windows["recent"], windows["prior"]
    lines = [
        f"recent {recent['start']} → {recent['end']}  ·  prior {prior['start']} → {prior['end']}",
        f"data fetched {fetched_at}" if fetched_at else "",
        "cached in ~/.stackshift/cache.json (7-day TTL) — pass --refresh to re-fetch",
    ]
    return Panel("\n".join(line for line in lines if line), title="Windows")


def _row_cells(row: dict) -> list[str]:
    verdict = row["verdict"]
    return [
        row["name"],
        f"{row['recent_count']:,}",
        f"{row['recent_share'] * 100:.2f}%",
        f"{row['delta_pp']:+.3f}",
        f"[{_VERDICT_STYLE[verdict]}]{verdict}[/{_VERDICT_STYLE[verdict]}]",
    ]


def _table(title: str) -> Table:
    table = Table(title=title)
    table.add_column("Language", style="bold")
    table.add_column("New repos (recent)", justify="right")
    table.add_column("Share", justify="right")
    table.add_column("Δ share (pp)", justify="right")
    table.add_column("Verdict")
    return table


@app.command()
def board(
    json_out: bool = typer.Option(False, "--json", help="Output machine-readable JSON"),
    refresh: bool = typer.Option(False, "--refresh", help="Ignore the cache and re-fetch"),
    sort: str = typer.Option("delta", "--sort", help="Sort by 'delta' (share change) or 'volume' (new repos)"),
) -> None:
    """Show every curated language, growing vs declining."""
    if sort not in ("delta", "volume"):
        _print_error(ValueError(f"--sort must be 'delta' or 'volume', got {sort!r}"))
        raise typer.Exit(1)

    try:
        data = signal.build_board(refresh=refresh)
    except StackShiftError as exc:
        _print_error(exc)
        raise typer.Exit(1)

    if json_out:
        console.print(json.dumps(data, indent=2))
        return

    key = "delta_pp" if sort == "delta" else "recent_count"
    table = _table("New public repos by language")
    for row in sorted(data["languages"], key=lambda item: item[key], reverse=True):
        table.add_row(*_row_cells(row))
    console.print(table)
    console.print(_footer(data["windows"], data["fetched_at"]))


@app.command()
def check(
    language: str = typer.Argument(..., help="Language to check, e.g. Rust or 'Jupyter Notebook'"),
    json_out: bool = typer.Option(False, "--json", help="Output machine-readable JSON"),
    refresh: bool = typer.Option(False, "--refresh", help="Ignore the cache and re-fetch"),
) -> None:
    """Show the growing-vs-declining signal for one language."""
    try:
        row = signal.check_language(language, refresh=refresh)
    except StackShiftError as exc:
        _print_error(exc)
        raise typer.Exit(1)

    if json_out:
        console.print(json.dumps(row, indent=2))
        return

    table = _table(f"{row['name']} vs all new public repos")
    table.add_row(*_row_cells(row))
    console.print(table)
    console.print(_footer(signal.windows()))


@app.command()
def serve(port: int = typer.Option(8460, "--port", min=1, max=65535, help="Local HTTP port")) -> None:
    """Serve the local StackShift web app."""
    from stackshift.server import main

    main(port)
