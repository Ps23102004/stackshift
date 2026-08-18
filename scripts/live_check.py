"""Hit GitHub's real repo-search endpoint once and report what came back."""

from __future__ import annotations

import requests

from stackshift.github_client import SEARCH_URL, build_query, resolve_token


def main() -> int:
    token = resolve_token()
    if not token:
        print("WARN: no GITHUB_TOKEN and no `gh auth token` — using the 10/min unauthenticated limit")

    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"token {token}"
    query = build_query("Rust", "2026-02-18", "2026-08-18")

    try:
        response = requests.get(
            SEARCH_URL, headers=headers, params={"q": query, "per_page": 1}, timeout=15
        )
        status = response.status_code
        if status != 200:
            raise ValueError(f"unexpected HTTP status {status}")
        total = response.json()["total_count"]
        if not isinstance(total, int):
            raise ValueError("total_count is not an integer")
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        status = getattr(locals().get("response", None), "status_code", "no response")
        print(f"FAIL GitHub repo search: {status} ({exc})")
        return 1

    limits = {k: v for k, v in response.headers.items() if k.lower().startswith("x-ratelimit")}
    print(f"PASS GitHub repo search: {status} (total_count={total:,} for {query!r})")
    print("     " + "  ".join(f"{k}={v}" for k, v in sorted(limits.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
