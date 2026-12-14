"""The command line. This is the only module that prints or reads today's date."""

import argparse
from datetime import date

from mailroom.checks import check_issue
from mailroom.dates import next_send_date
from mailroom.issue import read_issue
from mailroom.subscribers import (
    count_by_group,
    count_joined_since,
    count_with_consent,
    import_subscribers,
    load_subscribers,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mailroom", description="Kettlebird Tea Steep Club newsletter tool")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("subscribers", help="count subscribers")
    p.add_argument("--since-days", type=int, help="only count people who joined in the last N days")
    p.add_argument("--run-date", type=date.fromisoformat, help="pretend today is this date (YYYY-MM-DD)")

    p = sub.add_parser("next-send", help="show the next send dates")
    p.add_argument("--run-date", type=date.fromisoformat, help="pretend today is this date (YYYY-MM-DD)")

    p = sub.add_parser("check", help="check an issue file against the email rules")
    p.add_argument("issue", help="path to the issue file, e.g. issues/issue-01.md")

    p = sub.add_parser("import", help="check a CSV of new sign-ups, row by row")
    p.add_argument("file", help="path to the CSV, e.g. data/new-signups.csv")
    p.add_argument("--run-date", type=date.fromisoformat, help="pretend today is this date (YYYY-MM-DD)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    run_date = getattr(args, "run_date", None) or date.today()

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

    if args.command == "check":
        problems = check_issue(read_issue(args.issue))
        for problem in problems:
            print(problem)
        if problems:
            return 1
        print("OK")
        return 0

    if args.command == "import":
        results = import_subscribers(args.file, run_date=run_date)
        for r in results:
            if r.ok:
                print(f"accepted {r.name}")
            else:
                print(f"rejected {r.name}: {'; '.join(r.problems)}")
        return 0 if all(r.ok for r in results) else 1

    return 2
