# Reviewing a Mailroom pull request

Use this guide for every pull request, whether a person or Claude reviews it.
It comes from the rules in `AGENTS.md`.

The **checks** job already runs the tests, pyright and `mailroom check` on
every issue, so don't spend time re-running them. Spend it on what no test
can catch. Section 1 matters most.

For each problem, quote the file and line, say which rule it breaks, and
suggest the fix. If nothing is wrong, say so in one line. Don't invent problems.

## 1. Rules no test can catch (check these first)

1. **No real people's data.** `data/`, `issues/`, tests and examples hold
   made-up people only. Flag any real-looking name with a real email domain
   (gmail.com, outlook.com, a company domain), phone number, or street
   address, other than Kettlebird's own "12 Leaf Lane, Portland, OR 97201".
   A test may use a real domain only to prove that the domain is *refused*
   (as `sara.ali@gmail.com` does).
2. **Sending stays on practice rails.** Any change to `mailer.py`,
   `batch.py`, `sdk.py` or the `send*` commands must keep both guards in
   front of every request: the server must be on this machine
   (`check_api_url`), and every recipient must be at @example.com or
   @resend.dev (`check_recipient`). Flag any new path to the network that
   skips them, any widened allow-list, and any default that points at a
   real service.
3. **Never retry a 4xx.** Retry only no connection, a timeout, 429 or a
   5xx, at most 3 tries with growing waits. Flag a retry on any other 4xx,
   an unbounded loop, or a retry without a wait.
4. **Every send carries an idempotency key** built from the issue and the
   recipient. Flag a send without one, or a key that would change between
   retries of the same email (for example one containing a time or a random
   value).
5. **Tests were written first and still mean the same thing.** Flag any PR
   that changes an *expected answer* in an existing test without saying
   why in the PR description. "To make it pass" is not a reason.
6. **One behaviour per change.** Flag a PR that mixes unrelated changes
   (for example a new rule plus a refactor of sending) and suggest splitting it.
7. **Predictions are never edited.** Flag any change to an existing
   prediction in `notes/predictions.md`. Adding a new one is fine.
8. **Only `commands.py` prints or reads today's date.** Other modules
   return values and take the run date as an argument. Flag `print(`,
   `date.today()` or `datetime.now()` outside `src/mailroom/commands.py`.
9. **Every test is named for the behaviour it checks.** A reader should
   know what is expected from the name alone, as in
   `test_report_counts_8_per_group_for_24_subscribers`. Flag names like
   `test_1`, `test_misc`, `test_it_works` or `test_new_stuff`, and suggest
   a name that says the behaviour.

## 2. Errors and messages

- A missing file or wrong columns: one plain sentence, no traceback,
  exit code 2. Problems found: each one listed with its row and field,
  exit code 1. Flag any new path that can end in a raw traceback.
- Messages are plain English a newsletter editor understands, and say
  what to do next.

## 3. Decisions already made (don't reopen them)

- Length means Python's `len()` (code points). Don't suggest counting
  what a reader sees, or bytes.
- Text files are read as `utf-8-sig` because Windows tools add a BOM.
  Flag a new `open(...)` of an issue or CSV with plain `utf-8`.
- Python 3.12+, managed with uv. Flag `pip install` in docs or code; use
  `uv add`.

## 4. The pull request itself

- The description follows the template: **What changed**, **Why**,
  **Evidence** (real output of `uv run pytest`, `uv run pyright` and
  `uv run mailroom check issues/issue-01.md`), and **Risk**.
- Evidence must be real output, not "tests pass". Flag a missing or
  summarised Evidence section.
- Risk says whether sending code is touched. If it is, a code owner must
  approve as well (see `.github/CODEOWNERS`, from Step 23).
