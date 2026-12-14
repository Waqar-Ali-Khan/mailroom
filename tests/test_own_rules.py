"""Step 12: our own rules on top of the schema."""

from datetime import date

import pytest

from mailroom.commands import main
from mailroom.subscribers import Subscriber, import_subscribers, own_rule_problems

RUN_DATE = date(2026, 11, 20)


def make(**changes: object) -> Subscriber:
    data: dict[str, object] = {
        "first_name": "Maria",
        "last_name": "Lopez",
        "email": "maria.lopez@example.com",
        "group": "tea-curious",
        "joined_on": "2026-11-02",
        "consent": "waitlist form",
    }
    data.update(changes)
    return Subscriber.model_validate(data)


def test_a_good_subscriber_breaks_no_own_rule() -> None:
    assert own_rule_problems(make(), RUN_DATE) == []


def test_address_not_at_example_com_is_a_problem() -> None:
    problems = own_rule_problems(make(email="sara.ali@gmail.com"), RUN_DATE)
    assert len(problems) == 1
    assert problems[0].startswith("email:")


def test_joining_after_the_run_date_is_a_problem() -> None:
    problems = own_rule_problems(make(joined_on="2027-01-15"), RUN_DATE)
    assert len(problems) == 1
    assert problems[0].startswith("joined_on:")


def test_joining_on_the_run_date_is_fine() -> None:
    assert own_rule_problems(make(joined_on="2026-11-20"), RUN_DATE) == []


def test_import_with_run_date_accepts_only_maria_and_ines() -> None:
    results = import_subscribers("data/new-signups.csv", run_date=RUN_DATE)
    assert [r.name for r in results if r.ok] == ["Maria Lopez", "Ines Costa"]


def test_import_command_with_run_date(capsys: pytest.CaptureFixture[str]) -> None:
    main(["import", "data/new-signups.csv", "--run-date", "2026-11-20"])
    out = capsys.readouterr().out
    accepted = [line for line in out.splitlines() if line.startswith("accepted")]
    assert accepted == ["accepted Maria Lopez", "accepted Ines Costa"]
    assert "rejected Sara Ali: email:" in out
    assert "rejected Tom Lee: joined_on:" in out
