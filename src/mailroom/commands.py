"""The command line. This is the only module that prints or reads today's date.

Exit codes: 0 all good, 1 problems found (each one reported), 2 cannot run at
all (missing file, wrong columns, bad arguments).
"""

import argparse
import asyncio
import json
import sys
from datetime import date
from pathlib import Path

from mailroom.batch import send_all
from mailroom.checks import check_issue
from mailroom.dates import next_send_date
from mailroom.guard import refusals
from mailroom.issue import Issue, read_issue
from mailroom.mailer import Mailer, SendFailed, SendRefused, ServerDown, Settings, idempotency_key
from mailroom.sdk import send_with_sdk
from mailroom.plan import build_plan, fill_text, write_plan
from mailroom.report import DamagedLog, build_report, read_sent, write_sent
from mailroom.subscribers import (
    SUBSCRIBERS_FILE,
    BadRows,
    FileStopped,
    count_by_group,
    count_joined_since,
    count_with_consent,
    import_subscribers,
    load_subscribers,
)

EXIT_OK, EXIT_PROBLEMS, EXIT_STOPPED = 0, 1, 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mailroom", description="Kettlebird Tea Steep Club newsletter tool")
    sub = parser.add_subparsers(dest="command", required=True)

    def run_date_option(p: argparse.ArgumentParser) -> None:
        p.add_argument("--run-date", type=date.fromisoformat, help="pretend today is this date (YYYY-MM-DD)")

    p = sub.add_parser("subscribers", help="count subscribers")
    p.add_argument("--since-days", type=int, help="only count people who joined in the last N days")
    p.add_argument("--subscribers", default=SUBSCRIBERS_FILE, help=f"subscriber CSV (default {SUBSCRIBERS_FILE})")
    run_date_option(p)

    p = sub.add_parser("next-send", help="show the next send dates")
    run_date_option(p)

    p = sub.add_parser("check", help="check an issue file against the email rules")
    p.add_argument("issue", help="path to the issue file, e.g. issues/issue-01.md")

    p = sub.add_parser("import", help="check a CSV of new sign-ups, row by row")
    p.add_argument("file", help="path to the CSV, e.g. data/new-signups.csv")
    p.add_argument("--strict", action="store_true", help="stop at the first problem")
    run_date_option(p)

    p = sub.add_parser("send", help="check an issue, then plan (or send) one email per subscriber")
    p.add_argument("issue", help="path to the issue file, e.g. issues/issue-01.md")
    p.add_argument("--dry-run", action="store_true", help="write outbox/plan.json instead of sending")
    p.add_argument("--subscribers", default=SUBSCRIBERS_FILE, help=f"subscriber CSV (default {SUBSCRIBERS_FILE})")
    p.add_argument("--outbox", default="outbox", help="folder for plan.json (default outbox)")
    p.add_argument("--latency", type=float, default=0.0, help="pretend each request takes this many extra seconds")
    p.add_argument("--at-once", type=int, default=1, help="how many emails may be in flight at once (default 1)")
    run_date_option(p)

    p = sub.add_parser("send-one", help="send one checked issue to one practice address")
    p.add_argument("issue", help="path to the issue file, e.g. issues/issue-01.md")
    p.add_argument("--to", required=True, help="recipient, e.g. delivered@resend.dev")
    p.add_argument("--first-name", default="there", help="name for {{first_name}} (default: there)")
    p.add_argument("--sdk", action="store_true", help="send through the official resend package instead")

    sub.add_parser(
        "guard",
        help="read a Claude Code hook's tool call (JSON on stdin); exit 2 if an email goes to a non-practice address",
    )

    p = sub.add_parser("fetch", help="look up one sent email on the practice server by id")
    p.add_argument("id", help="the id printed by send-one")

    p = sub.add_parser("report", help="summarise the last send from outbox/sent.json")
    p.add_argument("--outbox", default="outbox", help="folder holding sent.json (default outbox)")
    p.add_argument("--subscribers", default=SUBSCRIBERS_FILE, help=f"subscriber CSV (default {SUBSCRIBERS_FILE})")
    return parser


def plural(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def stop(message: str) -> int:
    """Print one plain sentence to stderr; no traceback."""
    print(message, file=sys.stderr)
    return EXIT_STOPPED


def read_stdin() -> str:
    """Standard input as text. Read the bytes as utf-8-sig when we can: Windows
    PowerShell puts a BOM in front of piped text, whatever the console encoding."""
    buffer = getattr(sys.stdin, "buffer", None)
    if buffer is not None:
        return buffer.read().decode("utf-8-sig")
    return sys.stdin.read().removeprefix("\ufeff")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    run_date = getattr(args, "run_date", None) or date.today()
    try:
        return run(args, run_date)
    except FileStopped as error:
        return stop(str(error))
    except BadRows as error:
        print(error, file=sys.stderr)
        return EXIT_PROBLEMS


def run(args: argparse.Namespace, run_date: date) -> int:
    if args.command == "subscribers":
        rows = load_subscribers(args.subscribers)
        print(f"Total: {len(rows)}")
        for group, count in count_by_group(rows).items():
            print(f"{group}: {count}")
        print(f"With consent: {count_with_consent(rows)}")
        if args.since_days is not None:
            joined = count_joined_since(rows, run_date, args.since_days)
            print(f"Joined in the last {args.since_days} days: {joined}")
        return EXIT_OK

    if args.command == "next-send":
        first = next_send_date(run_date)
        print(f"Next send: {first}")
        print(f"Then: {next_send_date(first)}")
        return EXIT_OK

    if args.command == "check":
        try:
            text = read_issue(args.issue)
        except OSError:
            return stop(f"Cannot read the issue file {args.issue}: check the name and try again.")
        problems = check_issue(text)
        for problem in problems:
            print(problem)
        if problems:
            return EXIT_PROBLEMS
        print("OK")
        return EXIT_OK

    if args.command == "import":
        results = import_subscribers(args.file, run_date=run_date, strict=args.strict)
        good = sum(1 for r in results if r.ok)
        problem_count = 0
        for r in results:
            if r.ok:
                print(f"accepted {r.name}")
            for p in r.problems:
                problem_count += 1
                print(f"rejected {r.name}: {p} (row {r.row})")
        if args.strict and problem_count:
            print("stopped at the first problem (--strict)")
        print(f"{plural(good, 'good subscriber')}, {plural(problem_count, 'problem')}")
        return EXIT_PROBLEMS if problem_count else EXIT_OK

    if args.command == "send":
        try:
            text = read_issue(args.issue)
        except OSError:
            return stop(f"Cannot read the issue file {args.issue}: check the name and try again.")
        problems = check_issue(text)
        if problems:
            for problem in problems:
                print(problem)
            print("Not sent: fix the issue first. No plan was written.")
            return EXIT_PROBLEMS
        plan = build_plan(Issue.from_text(text), load_subscribers(args.subscribers))
        if args.dry_run:
            path = write_plan(plan, Path(args.outbox))
            print(f"Planned {len(plan)} emails for {run_date}: {path.as_posix()}")
            return EXIT_OK
        if args.at_once < 1:
            return stop("--at-once must be 1 or more.")
        mode = "one by one" if args.at_once == 1 else f"up to {args.at_once} at once"
        print(f"Sending {len(plan)} emails for {run_date}, {mode}...")
        try:
            batch = asyncio.run(
                send_all(
                    plan, Settings.from_env(), latency=args.latency, at_once=args.at_once, issue_path=args.issue
                )
            )
        except (SendRefused, ServerDown) as error:
            return stop(str(error))
        outcomes = batch.outcomes
        sent = sum(1 for o in outcomes if o.status == "sent")
        for o in outcomes:
            if o.status != "sent":
                print(f"failed {o.to}: {o.error}")
        try:
            log = write_sent(outcomes, Path(args.outbox))
        except OSError:
            # The emails have already gone: report them, then say the log is missing.
            print(f"Sent {sent} of {len(outcomes)} in {batch.seconds:.1f} seconds")
            stop(f"The send log could not be written to {Path(args.outbox, 'sent.json').as_posix()}: check that folder.")
            return EXIT_PROBLEMS
        print(f"Sent {sent} of {len(outcomes)} in {batch.seconds:.1f} seconds (log: {log.as_posix()})")
        return EXIT_OK if sent == len(outcomes) else EXIT_PROBLEMS

    if args.command == "send-one":
        try:
            text = read_issue(args.issue)
        except OSError:
            return stop(f"Cannot read the issue file {args.issue}: check the name and try again.")
        problems = check_issue(text)
        if problems:
            for problem in problems:
                print(problem)
            print("Not sent: fix the issue first.")
            return EXIT_PROBLEMS
        issue = Issue.from_text(text)
        key = idempotency_key(args.issue, args.to)
        body = fill_text(issue, args.first_name)
        try:
            settings = Settings.from_env()
            mailer = Mailer(settings)
            if args.sdk:
                result = send_with_sdk(settings, args.to, issue.subject or "", body, idempotency_key=key)
            else:
                result = mailer.send(args.to, issue.subject or "", body, idempotency_key=key)
            print(f"Status {result.status}, id {result.id} (key {key}{', via resend package' if args.sdk else ''})")
            stored = mailer.fetch(result.id)
            print(f"Fetched back: {stored.get('status')} to {', '.join(stored.get('to', []))}: {stored.get('subject')}")
        except (SendRefused, ServerDown) as error:
            return stop(str(error))
        except SendFailed as error:
            print(error, file=sys.stderr)
            return EXIT_PROBLEMS
        return EXIT_OK

    if args.command == "fetch":
        try:
            stored = Mailer(Settings.from_env()).fetch(args.id)
        except (SendRefused, ServerDown) as error:
            return stop(str(error))
        except SendFailed as error:
            print(error, file=sys.stderr)
            return EXIT_PROBLEMS
        print(f"{stored.get('id')}: {stored.get('status')} to {', '.join(stored.get('to', []))}: {stored.get('subject')}")
        return EXIT_OK

    if args.command == "report":
        try:
            entries = read_sent(Path(args.outbox))
        except FileNotFoundError:
            return stop(f"No send log at {Path(args.outbox, 'sent.json').as_posix()}: run mailroom send first.")
        except DamagedLog:
            return stop(f"The send log at {Path(args.outbox, 'sent.json').as_posix()} is damaged: run mailroom send again.")
        except OSError:
            return stop(f"Cannot read the send log at {Path(args.outbox, 'sent.json').as_posix()}: check that folder.")
        report = build_report(entries, load_subscribers(args.subscribers))
        print(f"Sent: {report.sent} of {report.total}")
        for group, count in report.by_group.items():
            print(f"{group}: {count}")
        if not report.failures:
            print("Failures: none")
            return EXIT_OK
        print(f"Failures: {len(report.failures)}")
        for f in report.failures:
            print(f"  {f['recipient']}: {f.get('error', f['status'])}")
        return EXIT_PROBLEMS

    if args.command == "guard":
        try:
            call = json.loads(read_stdin())
        except (json.JSONDecodeError, UnicodeDecodeError):
            return stop("Cannot read the hook's tool call: expected JSON on standard input.")
        if not isinstance(call, dict) or not isinstance(call.get("tool_input", {}), dict):
            return stop("Cannot read the hook's tool call: expected a JSON object with tool_name and tool_input.")
        problems = refusals(str(call.get("tool_name", "")), call.get("tool_input") or {})
        for problem in problems:
            print(problem, file=sys.stderr)
        return EXIT_STOPPED if problems else EXIT_OK

    return EXIT_STOPPED
