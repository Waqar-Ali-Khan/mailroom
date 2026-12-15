# Mailroom: rules for anyone working here (people and agents)

Mailroom is a small Python command-line tool for the Kettlebird Tea
"Steep Club" newsletter. It counts subscribers, checks an issue before
it goes out, and sends it to a practice mail server.

## How I learn
- I am new to Python. I have completed up to 15.9 of The AI Agent Factory,
  and I update this number as I learn.
- Write only with what I have learned. If something new would really help,
  stop and tell me its name in one line. I decide.
- When the code uses something new, show me that piece first and ask me to
  predict what it does.

## Project
- Python 3.12+, managed with uv. Run everything with `uv run ...`.
- Never install packages with pip; use `uv add <package>`.

## How we work
- Behaviors first: I give the expected answers, you write them as checks,
  show them failing, then write the code. (Step 1)
- I decide the test cases and their answers. Never change an expected
  answer to make a test pass. (Step 5)
- When something breaks, show me the full error before changing anything.
  (Step 3)
- Keep changes small: one behaviour per step, one commit per step.
- Before each run, write a prediction in `notes/predictions.md`.
  Never edit a prediction after the run.

## Code
- Never read today's date inside the logic. Pass the run date in. (Step 2)
- One module per job. Only the commands module prints. (Step 8)
- Every function has type hints, and pyright must be clean. (Step 9)
- Pass Subscriber and Issue objects around, never raw rows or raw text.
  (Step 10)
- Data from outside goes through the model before any code uses it.
  (Step 11)
- The model checks the shape. Our own rules check the meaning. (Step 12)
- Report every problem with its row. No traceback for a user's mistake.
  (Step 13)
- JSON read from a file is outside data: it goes through a model too.
  (Step 14)

## Pull requests
- Every change goes on a branch and arrives as a pull request. Nobody
  pushes to main. (Step 19)
- A pull request shows its evidence: the real output of `uv run pytest`,
  `uv run pyright` and `uv run mailroom check`, pasted, not summarised.
  The template in `.github/pull_request_template.md` asks for it. (Step 20)
- The checks must pass before a merge: GitHub blocks main until the
  `checks` job is green. (Step 21)
- Reviewers read REVIEW.md: Claude reviews every pull request against it,
  and so does any person. (Step 22)
- Undo a bad merge with a revert pull request, never by deleting the
  commit, then add the test that would have caught it. (Step 24)

## Decisions
- Length means Python's `len()`: the number of Unicode code points.
  "👍🏽 Thanks for joining" is 21, not the 20 a reader sees and not its
  27 UTF-8 bytes. One rule everywhere, simple to test, a little strict on
  emoji. Pinned by tests in `tests/test_checks.py`.

## Sending
- The key and the address come from the environment (`RESEND_API_KEY`,
  `RESEND_API_URL`). Sending works only against localhost. (Step 15)
- Only ever send to a practice server on this machine, and only to
  @example.com or @resend.dev addresses. The code refuses anything else.
- Send with a limit on how many at once. (Step 17)
- Never retry a 4xx: the server has said no, and asking again gets the
  same answer (or worse, a duplicate). Show the server's message instead.
- Retry only no connection, a timeout, 429 or a 5xx: at most 3 tries,
  waits growing (0.5 s, 1 s).
- Every send carries an idempotency key built from the issue and the
  recipient (`issue-01/ayesha.khan@example.com`), so retries never duplicate.
- Read text files as `utf-8-sig`: Windows tools often add a BOM.
- Tests never need the practice server running (use httpx.MockTransport).

## Data
- `data/` holds made-up practice data only. Never put real people's
  details in this repository.
