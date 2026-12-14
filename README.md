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

Sending (needs the practice server: `npx emulate@0.12.3 start --service resend`):

```
uv run mailroom send-one issues/issue-01.md --to delivered@resend.dev [--sdk]
uv run mailroom fetch <id>
uv run mailroom send issues/issue-01.md --run-date 2026-12-07 --latency 0.3 [--at-once 5]
uv run mailroom report [--outbox outbox] [--subscribers data/subscribers.csv]
```

A real send also writes `outbox/sent.json` (each email's id, recipient
and status); `report` prints how many each group got and any failures.

Guard for Claude Code hooks (reads the tool call as JSON on standard input;
for `send-email` and `send-batch-emails` it checks every to, cc and bcc address
and exits 2 with the reason on standard error if any is not a practice address):

```
echo '{"tool_name":"send-email","tool_input":{"to":"sara.ali@gmail.com"}}' | uv run mailroom guard
```

Settings: `RESEND_API_URL` (default `http://localhost:4000`) and
`RESEND_API_KEY` (default `re_practice`). Mailroom refuses any server that
is not on this machine and any recipient not at @example.com or @resend.dev.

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
