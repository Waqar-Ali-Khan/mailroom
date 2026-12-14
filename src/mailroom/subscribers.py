"""Reading, validating and counting subscribers."""

import csv
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints, ValidationError

from mailroom.dates import days_before

SUBSCRIBERS_FILE = "data/subscribers.csv"

Group = Literal["tea-curious", "gift-buyers", "daily-drinkers"]
NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Subscriber(BaseModel):
    """One subscriber. Pydantic checks every field when the object is made."""

    model_config = ConfigDict(frozen=True)

    first_name: NonEmpty
    last_name: str
    email: EmailStr
    group: Group
    joined_on: date
    consent: NonEmpty


@dataclass
class RowResult:
    """What happened to one CSV row on import."""

    row: int  # line number in the file; the header is line 1
    name: str
    subscriber: Subscriber | None = None
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.subscriber is not None


def describe(error: ValidationError) -> list[str]:
    """Turn a Pydantic error into short 'field: reason' lines."""
    return [f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in error.errors()]


ALLOWED_DOMAIN = "@example.com"


def own_rule_problems(subscriber: Subscriber, run_date: date) -> list[str]:
    """Our own rules, on top of the schema.

    The date rule cannot live in the model: a model only sees the row, and
    "joined after the run date" depends on *when* we run. Putting date.today()
    inside the model would make the same row valid one day and invalid the
    next, and would break the rule that only the command line reads today.
    So the run date is passed in here. The domain rule could live in the
    model, but it is a Kettlebird policy rather than the shape of an address,
    so it sits with the other policy rule.
    """
    problems: list[str] = []
    if not subscriber.email.lower().endswith(ALLOWED_DOMAIN):
        problems.append(f"email: must be an {ALLOWED_DOMAIN} address (practice data only)")
    if subscriber.joined_on > run_date:
        problems.append(f"joined_on: {subscriber.joined_on} is after the run date {run_date}")
    return problems


def import_subscribers(path: str, run_date: date | None = None) -> list[RowResult]:
    """Validate every row; never stop at the first bad one.

    With a run_date, our own rules are checked too.
    """
    results: list[RowResult] = []
    with open(path, newline="", encoding="utf-8") as f:
        for line, row in enumerate(csv.DictReader(f), start=2):
            name = f"{row.get('first_name', '')} {row.get('last_name', '')}".strip()
            try:
                subscriber = Subscriber.model_validate(row)
            except ValidationError as error:
                results.append(RowResult(line, name, problems=describe(error)))
                continue
            problems = own_rule_problems(subscriber, run_date) if run_date else []
            if problems:
                results.append(RowResult(line, name, problems=problems))
            else:
                results.append(RowResult(line, name, subscriber))
    return results


def load_subscribers(path: str = SUBSCRIBERS_FILE) -> list[Subscriber]:
    """Read the subscriber CSV. Raises ValueError if any row is invalid."""
    results = import_subscribers(path)
    bad = [r for r in results if not r.ok]
    if bad:
        first = bad[0]
        raise ValueError(f"{path} line {first.row} ({first.name}): {'; '.join(first.problems)}")
    return [r.subscriber for r in results if r.subscriber is not None]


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
