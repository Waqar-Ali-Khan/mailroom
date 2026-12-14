"""Mailroom: a small tool for the Kettlebird Tea Steep Club newsletter."""

import csv
import sys
from collections import Counter

SUBSCRIBERS_FILE = "data/subscribers.csv"


def load_subscribers(path=SUBSCRIBERS_FILE):
    """Read the subscriber CSV and return one dict per row."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def count_by_group(rows):
    """Return {group: count}, sorted by group name."""
    return dict(sorted(Counter(row["group"] for row in rows).items()))


def count_with_consent(rows):
    """Count rows whose consent field is not empty."""
    return sum(1 for row in rows if row["consent"].strip())


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args[:1] != ["subscribers"]:
        print("usage: mailroom.py subscribers")
        return 2
    rows = load_subscribers()
    print(f"Total: {len(rows)}")
    for group, count in count_by_group(rows).items():
        print(f"{group}: {count}")
    print(f"With consent: {count_with_consent(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
