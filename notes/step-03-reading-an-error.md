# Step 3: Reading an error

Set Jonas Berg's `joined_on` to `2026-02-30`, then ran:

    uv run mailroom.py subscribers --since-days 30 --run-date 2026-11-20

Read bottom-up:

1. Last line, the error itself:
   `ValueError: day 30 must be in range 1..28 for month 2 in year 2026`.
   February 2026 has no 30th, so the text is not a real date.
2. One frame up: it failed in `date.fromisoformat(row["joined_on"])`
   inside `count_joined_since`.
3. Further up: `main` called it because of `--since-days`.
4. The totals printed before the crash, because dates are only read
   when `--since-days` is used.

The traceback does not say which row was bad; that is fixed by design
in Step 13. The file was restored with `git checkout -- data/subscribers.csv`.
