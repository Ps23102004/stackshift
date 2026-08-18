# StackShift

An honest growing-vs-declining signal for a given tech stack, built from real public GitHub language-usage data rather than vibes or sponsored "state of X" surveys. Ask it whether Rust is actually growing and it answers with a number it can show its work for.

## No model in the loop

There is no LLM here, deliberately. StackShift asks GitHub how many public repos of a language were created in two adjacent six-month windows and does arithmetic on the answer. Nothing summarises, nothing interprets, nothing hallucinates a trend. **The numbers are the product** — if you disagree with the verdict you can recompute it by hand from the same two counts.

## The metric, in plain English

1. Two windows: **recent** = the trailing 182 days, **prior** = the 182 days immediately before that.
2. For each language, ask GitHub's repo search how many public repos were created in each window.
3. Ask the same question with no language filter — that's the denominator, all new public repos in that window.
4. **Share** = the language's repos ÷ all repos, per window. Share, not raw count, because GitHub itself keeps growing; raw counts make everything look like it's winning.
5. **Δ share (pp)** = recent share − prior share, in percentage points. This is the honest "how much of the pie moved" number.
6. **% change** = recent share ÷ prior share − 1. The verdict is `growing` at +5% or more, `declining` at −5% or less, `flat` in between. If the prior share was zero there is nothing to divide by, so the verdict falls back to "any new repos at all = growing".

## Three things this signal is not

- **`total_count` is an approximation.** GitHub's search API says so itself with an `incomplete_results` flag, and counts for very large queries can drift between calls. Treat the third significant figure as noise.
- **"Language" is a guess.** It's GitHub Linguist's *primary* language for the repo, inferred from file extensions and heuristics. A Rust project with a big JS frontend may count as neither what you'd expect.
- **New-repo share is not production usage.** This measures what people are *starting*, not what runs the world. A language can be enormously deployed and flat here; a toy language can spike here and be deployed nowhere.

## Install

```sh
pip install -e .
```

Set `GITHUB_TOKEN`, or be logged into the `gh` CLI — StackShift falls back to `gh auth token`. Without either it still works, but GitHub's search limit drops from 30 requests/minute to 10 and a full board gets slow.

## Usage

```sh
stackshift board                    # every curated language, sorted by share change
stackshift board --sort volume      # sorted by new-repo count instead
stackshift board --refresh          # ignore the cache and re-fetch
stackshift board --json             # machine-readable

stackshift check Rust               # one language
stackshift check "Jupyter Notebook" --json

stackshift serve --port 8460        # local web app at http://127.0.0.1:8460/
```

Results are cached in `~/.stackshift/cache.json` for 7 days, so a warm board costs zero network calls. A cold board is up to 42 requests (20 languages × 2 windows + 2 denominators), paced against GitHub's real `X-RateLimit-*` response headers.

Real output, captured live 2026-08-18:

```
                        New public repos by language
┏━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ Language         ┃ New repos (recent) ┃  Share ┃ Δ share (pp) ┃ Verdict   ┃
┡━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━┩
│ Python           │          6,674,522 │ 13.47% │       +1.134 │ growing   │
│ TypeScript       │          4,819,616 │  9.73% │       +0.544 │ growing   │
│ Shell            │            426,942 │  0.86% │       +0.095 │ growing   │
│ Rust             │            261,854 │  0.53% │       +0.082 │ growing   │
│ Swift            │            147,398 │  0.30% │       +0.033 │ growing   │
│ Zig              │              8,377 │  0.02% │       -0.002 │ declining │
│ Elixir           │              8,081 │  0.02% │       -0.003 │ declining │
│ Scala            │              5,381 │  0.01% │       -0.004 │ declining │
│ Kotlin           │            289,625 │  0.58% │       -0.006 │ flat      │
│ Ruby             │             54,848 │  0.11% │       -0.011 │ declining │
│ Lua              │            121,995 │  0.25% │       -0.011 │ flat      │
│ Go               │            319,289 │  0.64% │       -0.013 │ flat      │
│ Dart             │            283,398 │  0.57% │       -0.083 │ declining │
│ C                │            378,375 │  0.76% │       -0.242 │ declining │
│ PHP              │            483,194 │  0.98% │       -0.265 │ declining │
│ C++              │            676,231 │  1.37% │       -0.395 │ declining │
│ C#               │            640,043 │  1.29% │       -0.406 │ declining │
│ Jupyter Notebook │          1,327,634 │  2.68% │       -0.800 │ declining │
│ JavaScript       │          5,366,366 │ 10.83% │       -0.949 │ declining │
│ Java             │          1,568,701 │  3.17% │       -0.955 │ declining │
└──────────────────┴────────────────────┴────────┴──────────────┴───────────┘
╭────────────────────────────────── Windows ───────────────────────────────────╮
│ recent 2026-02-18 → 2026-08-18  ·  prior 2025-08-20 → 2026-02-17             │
│ data fetched 2026-08-18T20:31:32.363952+00:00                                │
│ cached in ~/.stackshift/cache.json (7-day TTL) — pass --refresh to re-fetch  │
╰──────────────────────────────────────────────────────────────────────────────╯
```

`python scripts/live_check.py`:

```
PASS GitHub repo search: 200 (total_count=261,855 for 'language:Rust created:2026-02-18..2026-08-18')
     X-RateLimit-Limit=30  X-RateLimit-Remaining=28  X-RateLimit-Reset=1787085139  X-RateLimit-Resource=search  X-RateLimit-Used=2
```

## License

MIT
