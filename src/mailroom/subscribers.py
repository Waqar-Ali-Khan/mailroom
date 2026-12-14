"""Reading and counting subscribers."""

import csv
from collections import Counter
from datetime import date

from mailroom.dates import days_before, parse_date

SUBSCRIBERS_FILE = "data/subscribers.csv"

Row = dict[str, str]


def load_subscribers(path: str = SUBSCRIBERS_FILE) -> list[Row]:
    """Read the subscriber CSV and return one dict per row."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def count_by_group(rows: list[Row]) -> dict[str, int]:
    """Return {group: count}, sorted by group name."""
    return dict(sorted(Counter(row["group"] for row in rows).items()))


def count_with_consent(rows: list[Row]) -> int:
    """Count rows whose consent field is not empty."""
    return sum(1 for row in rows if row["consent"].strip())


def count_joined_since(rows: list[Row], run_date: date, days: int) -> int:
    """Count rows that joined on or after (run_date - days)."""
    cutoff = days_before(run_date, days)
    return sum(1 for row in rows if parse_date(row["joined_on"]) >= cutoff)
