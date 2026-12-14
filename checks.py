"""Plain checks for Mailroom, written before the code (Step 1)."""

from mailroom import count_by_group, count_with_consent, load_subscribers

rows = load_subscribers("data/subscribers.csv")

assert len(rows) == 24, f"expected 24 subscribers, got {len(rows)}"
assert count_by_group(rows) == {
    "daily-drinkers": 8,
    "gift-buyers": 8,
    "tea-curious": 8,
}, count_by_group(rows)
assert count_with_consent(rows) == 24, count_with_consent(rows)

print("all checks passed")
