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
```

## Tests

```
uv run pytest
```

## Layout

- `src/mailroom/` one module per job: `subscribers`, `dates`, `issue`,
  `checks`, `commands` (the only module that prints).
- `data/` made-up practice subscribers.
- `issues/` newsletter issues. `docs/email-rules.md` the rules they follow.
- `tests/` pytest tests.
