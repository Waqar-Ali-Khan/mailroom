"""The send log (outbox/sent.json) and the report built from it."""

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

from mailroom.batch import Outcome
from mailroom.subscribers import Subscriber

SENT_FILE = "sent.json"


def write_sent(outcomes: list[Outcome], outbox: Path) -> Path:
    """One entry per email: id, recipient, status (and the reason, if it failed)."""
    entries: list[dict[str, Any]] = []
    for o in outcomes:
        entry: dict[str, Any] = {"id": o.id, "recipient": o.to, "status": o.status}
        if o.error:
            entry["error"] = o.error
        entries.append(entry)
    outbox.mkdir(parents=True, exist_ok=True)
    path = outbox / SENT_FILE
    path.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    return path


class DamagedLog(ValueError):
    """sent.json exists but is not a list of entries with a recipient and a status."""


class SentEntry(BaseModel):
    """One line of the send log. sent.json is outside data, so it goes through a model."""

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    recipient: str
    status: str
    error: str | None = None


SENT_LOG = TypeAdapter(list[SentEntry])


def read_sent(outbox: Path) -> list[dict[str, Any]]:
    """Raises FileNotFoundError if nothing has been sent yet, DamagedLog if the log is unreadable."""
    try:
        text = (outbox / SENT_FILE).read_text(encoding="utf-8-sig")
        entries = SENT_LOG.validate_json(text)
    except UnicodeDecodeError as error:
        raise DamagedLog(str(error)) from error
    except ValidationError as error:
        raise DamagedLog("expected a list of entries, each with a recipient and a status") from error
    return [entry.model_dump(exclude_unset=True) for entry in entries]


@dataclass
class Report:
    total: int
    sent: int
    by_group: dict[str, int]
    failures: list[dict[str, Any]] = field(default_factory=list)


def build_report(entries: list[dict[str, Any]], subscribers: list[Subscriber]) -> Report:
    """Count sent emails per subscriber group, and collect the failures."""
    group_of = {s.email.lower(): s.group for s in subscribers}
    sent = [e for e in entries if e["status"] == "sent"]
    counts = Counter(group_of.get(str(e["recipient"]).lower(), "not a subscriber") for e in sent)
    return Report(
        total=len(entries),
        sent=len(sent),
        by_group=dict(sorted(counts.items())),
        failures=[e for e in entries if e["status"] != "sent"],
    )
