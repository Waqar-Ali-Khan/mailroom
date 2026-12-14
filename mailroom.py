"""Mailroom: a small tool for the Kettlebird Tea Steep Club newsletter."""

import argparse
import csv
import sys
from collections import Counter
from datetime import date, timedelta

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


def count_joined_since(rows, run_date, days):
    """Count rows that joined on or after (run_date - days)."""
    cutoff = run_date - timedelta(days=days)
    return sum(1 for row in rows if date.fromisoformat(row["joined_on"]) >= cutoff)


def next_send_date(run_date):
    """The first Monday of the month after run_date."""
    if run_date.month == 12:
        first = date(run_date.year + 1, 1, 1)
    else:
        first = date(run_date.year, run_date.month + 1, 1)
    # Monday is weekday 0.
    return first + timedelta(days=(0 - first.weekday()) % 7)


SUBJECT_LIMIT = 50


def header_value(issue_text, name):
    """Return the text after `Name:` on its header line, or None if there is no such line."""
    for line in issue_text.splitlines():
        if line.startswith(f"{name}:"):
            return line[len(name) + 1 :].strip()
    return None


def check_subject(issue_text):
    """Rule 1: a Subject line of 50 characters or fewer. Returns a list of problems."""
    subject = header_value(issue_text, "Subject")
    if subject is None:
        return ["Subject is missing: the issue must start with a 'Subject:' line"]
    if subject == "":
        return ["Subject is empty"]
    if len(subject) > SUBJECT_LIMIT:
        return [f"Subject is too long: {len(subject)} characters (limit {SUBJECT_LIMIT})"]
    return []


def build_parser():
    parser = argparse.ArgumentParser(prog="mailroom")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("subscribers", help="count subscribers")
    p.add_argument("--since-days", type=int, help="only count people who joined in the last N days")
    p.add_argument("--run-date", type=date.fromisoformat, help="pretend today is this date (YYYY-MM-DD)")

    p = sub.add_parser("next-send", help="show the next send dates")
    p.add_argument("--run-date", type=date.fromisoformat, help="pretend today is this date (YYYY-MM-DD)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    # The command line is the only place that reads today's date.
    run_date = args.run_date or date.today()

    if args.command == "subscribers":
        rows = load_subscribers()
        print(f"Total: {len(rows)}")
        for group, count in count_by_group(rows).items():
            print(f"{group}: {count}")
        print(f"With consent: {count_with_consent(rows)}")
        if args.since_days is not None:
            joined = count_joined_since(rows, run_date, args.since_days)
            print(f"Joined in the last {args.since_days} days: {joined}")
        return 0

    if args.command == "next-send":
        first = next_send_date(run_date)
        print(f"Next send: {first}")
        print(f"Then: {next_send_date(first)}")
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
