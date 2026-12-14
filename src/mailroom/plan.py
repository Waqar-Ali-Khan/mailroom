"""Building the send plan: one email per subscriber, every placeholder filled."""

import json
from pathlib import Path
from typing import TypedDict

from mailroom.issue import Issue
from mailroom.subscribers import Subscriber

COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://kettlebird.example/unsubscribe"


class PlannedEmail(TypedDict):
    to: str
    subject: str
    text: str


def fill_text(issue: Issue, first_name: str) -> str:
    """The issue body for one reader, with every placeholder filled."""
    return (
        issue.personalize(first_name)
        .replace("{{company_address}}", COMPANY_ADDRESS)
        .replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)
    )


def fill(issue: Issue, subscriber: Subscriber) -> str:
    return fill_text(issue, subscriber.first_name)


def build_plan(issue: Issue, subscribers: list[Subscriber]) -> list[PlannedEmail]:
    """One entry per subscriber, in the order of the subscriber file."""
    subject = issue.subject or ""
    return [{"to": s.email, "subject": subject, "text": fill(issue, s)} for s in subscribers]


def write_plan(plan: list[PlannedEmail], outbox: Path) -> Path:
    outbox.mkdir(parents=True, exist_ok=True)
    path = outbox / "plan.json"
    path.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
