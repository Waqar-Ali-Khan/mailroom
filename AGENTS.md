# Mailroom: rules for anyone working here (people and agents)

Mailroom is a small Python command-line tool for the Kettlebird Tea
"Steep Club" newsletter. It counts subscribers, checks an issue before
it goes out, and sends it to a practice mail server.

## Project
- Python 3.12+, managed with uv. Run everything with `uv run ...`.
- Never install packages with pip; use `uv add <package>`.

## How we work
- Test first: write or change the test, watch it fail, then make it pass.
- Never change an expected answer in a test just to make it pass.
- Keep changes small: one behaviour per step, one commit per step.
- Before each run, write a prediction in `notes/predictions.md`.
  Never edit a prediction after the run.

## Data
- `data/` holds made-up practice data only. Never put real people's
  details in this repository.
