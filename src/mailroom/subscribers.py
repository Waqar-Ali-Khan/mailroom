"""Reading and counting subscribers."""

import csv
from collections import Counter
from dataclasses import dataclass
from datetime import date

from mailroom.dates import days_before, parse_date

SUBSCRIBERS_FILE = "data/subscribers.csv"


@dataclass(frozen=True)
class Subscriber:
    first_name: str
    last_name: str
    email: str
    group: str
    joined_on: date
    consent: str


def load_subscribers(path: str = SUBSCRIBERS_FILE) -> list[Subscriber]:
    """Read the subscriber CSV and return one Subscriber per row."""
    with open(path, newline="", encoding="utf-8") as f:
        return [
            Subscriber(
                first_name=row["first_name"],
                last_name=row["last_name"],
                email=row["email"],
                group=row["group"],
                joined_on=parse_date(row["joined_on"]),
                consent=row["consent"],
            )
            for row in csv.DictReader(f)
        ]


def count_by_group(subscribers: list[Subscriber]) -> dict[str, int]:
    """Return {group: count}, sorted by group name."""
    return dict(sorted(Counter(s.group for s in subscribers).items()))


def count_with_consent(subscribers: list[Subscriber]) -> int:
    """Count subscribers whose consent field is not empty."""
    return sum(1 for s in subscribers if s.consent.strip())


def count_joined_since(subscribers: list[Subscriber], run_date: date, days: int) -> int:
    """Count subscribers who joined on or after (run_date - days)."""
    cutoff = days_before(run_date, days)
    return sum(1 for s in subscribers if s.joined_on >= cutoff)
