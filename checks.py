"""Plain checks for Mailroom, written before the code (Steps 1-2)."""

from datetime import date

from mailroom import (
    count_by_group,
    count_joined_since,
    count_with_consent,
    load_subscribers,
    next_send_date,
)

rows = load_subscribers("data/subscribers.csv")

# Step 1: counting
assert len(rows) == 24, f"expected 24 subscribers, got {len(rows)}"
assert count_by_group(rows) == {
    "daily-drinkers": 8,
    "gift-buyers": 8,
    "tea-curious": 8,
}, count_by_group(rows)
assert count_with_consent(rows) == 24, count_with_consent(rows)

# Step 2: dates (the run date is always passed in, never read here)
run_date = date(2026, 11, 20)
assert count_joined_since(rows, run_date, 30) == 7, count_joined_since(rows, run_date, 30)
# 2026-10-21 is exactly 30 days before the run date and counts.
assert count_joined_since([{"joined_on": "2026-10-21"}], run_date, 30) == 1
assert count_joined_since([{"joined_on": "2026-10-20"}], run_date, 30) == 0

assert next_send_date(date(2026, 11, 20)) == date(2026, 12, 7), next_send_date(date(2026, 11, 20))
assert next_send_date(date(2026, 12, 7)) == date(2027, 1, 4), next_send_date(date(2026, 12, 7))

print("all checks passed")
