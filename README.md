# Mailroom

A small Python tool for the Kettlebird Tea "Steep Club" newsletter:
it counts subscribers, checks an issue before it goes out, and sends it
to a practice mail server.

## Setup

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12+.

```
uv sync
uv run mailroom --help
```

## Commands

```
uv run mailroom subscribers [--since-days N] [--run-date YYYY-MM-DD]
uv run mailroom next-send [--run-date YYYY-MM-DD]
uv run mailroom check issues/issue-01.md
uv run mailroom import data/new-signups.csv [--run-date YYYY-MM-DD] [--strict]
uv run mailroom send issues/issue-01.md --dry-run [--run-date YYYY-MM-DD]
```

Exit codes: `0` all good, `1` problems found (each one listed),
`2` cannot run at all (missing file, wrong columns).

`send --dry-run` checks the issue first, then writes `outbox/plan.json`
with one email per subscriber. `outbox/` is never committed.

## Tests

```
uv run pytest
```

## Layout

- `src/mailroom/` one module per job: `subscribers`, `dates`, `issue`,
  `checks`, `plan`, `commands` (the only module that prints).
- `data/` made-up practice subscribers.
- `issues/` newsletter issues. `docs/email-rules.md` the rules they follow.
- `tests/` pytest tests.
