"""Step 11: the Pydantic Subscriber model and `mailroom import`."""

from datetime import date

import pytest
from pydantic import ValidationError

from mailroom.commands import main
from mailroom.subscribers import Subscriber, import_subscribers

GOOD = {
    "first_name": "Maria",
    "last_name": "Lopez",
    "email": "maria.lopez@example.com",
    "group": "tea-curious",
    "joined_on": "2026-11-02",
    "consent": "waitlist form",
}


def test_a_good_row_becomes_a_subscriber() -> None:
    s = Subscriber.model_validate(GOOD)
    assert s.joined_on == date(2026, 11, 2)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", ""),
        ("email", "not-an-email"),
        ("group", "Gift Buyers"),
        ("joined_on", "21/10/2026"),
        ("joined_on", "2026-02-30"),
        ("consent", ""),
        ("consent", "   "),
    ],
)
def test_bad_values_are_rejected_on_that_field(field: str, value: str) -> None:
    with pytest.raises(ValidationError) as info:
        Subscriber.model_validate({**GOOD, field: value})
    assert info.value.errors()[0]["loc"] == (field,)


def test_import_new_signups_accepts_and_rejects_the_right_people() -> None:
    results = import_subscribers("data/new-signups.csv")
    accepted = [r.name for r in results if r.ok]
    rejected = [r.name for r in results if not r.ok]
    assert accepted == ["Maria Lopez", "Sara Ali", "Tom Lee", "Ines Costa"]
    assert rejected == ["Omar Farooq", "Lena Weber", "Kofi Mensah", "Hana Sato"]


def test_every_rejection_has_a_reason() -> None:
    for r in import_subscribers("data/new-signups.csv"):
        assert r.ok == (r.problems == [])


def test_import_command_prints_one_line_per_row(capsys: pytest.CaptureFixture[str]) -> None:
    main(["import", "data/new-signups.csv"])
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[0].startswith("accepted") and "Maria Lopez" in lines[0]
    assert lines[1].startswith("rejected") and "Omar Farooq" in lines[1] and "email" in lines[1]


def test_existing_subscribers_still_all_valid() -> None:
    assert all(r.ok for r in import_subscribers("data/subscribers.csv"))
