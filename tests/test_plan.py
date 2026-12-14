"""Step 14: `send --dry-run` writes outbox/plan.json."""

import json
from pathlib import Path

import pytest

from mailroom.commands import main
from mailroom.issue import load_issue
from mailroom.plan import COMPANY_ADDRESS, UNSUBSCRIBE_URL, build_plan
from mailroom.subscribers import load_subscribers


def dry_run(outbox: Path, issue: str = "issues/issue-01.md") -> int:
    return main(["send", issue, "--dry-run", "--run-date", "2026-12-07", "--outbox", str(outbox)])


def test_plan_has_one_entry_per_subscriber() -> None:
    plan = build_plan(load_issue("issues/issue-01.md"), load_subscribers())
    assert len(plan) == 24


def test_first_entry_goes_to_ayesha_and_greets_her() -> None:
    first = build_plan(load_issue("issues/issue-01.md"), load_subscribers())[0]
    assert first["to"] == "ayesha.khan@example.com"
    assert first["subject"] == "The Steep Club opens Monday"
    assert first["text"].startswith("Hi Ayesha,")


def test_text_has_every_placeholder_filled() -> None:
    for entry in build_plan(load_issue("issues/issue-01.md"), load_subscribers()):
        assert "{{" not in entry["text"]
        assert COMPANY_ADDRESS in entry["text"]
        assert UNSUBSCRIBE_URL in entry["text"]


def test_company_address_and_unsubscribe_link_are_the_real_ones() -> None:
    assert COMPANY_ADDRESS == "12 Leaf Lane, Portland, OR 97201"
    assert UNSUBSCRIBE_URL == "https://kettlebird.example/unsubscribe"


def test_dry_run_writes_plan_json(tmp_path: Path) -> None:
    assert dry_run(tmp_path / "outbox") == 0
    plan = json.loads((tmp_path / "outbox" / "plan.json").read_text(encoding="utf-8"))
    assert len(plan) == 24
    assert plan[0]["to"] == "ayesha.khan@example.com"
    assert "Hi Ayesha" in plan[0]["text"]
    assert set(plan[0]) == {"to", "subject", "text"}


def test_a_failing_issue_writes_no_plan(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad = tmp_path / "bad.md"
    text = Path("issues/issue-01.md").read_text(encoding="utf-8")
    bad.write_text(text.replace("The Steep Club opens Monday", "s" * 60), encoding="utf-8")
    assert dry_run(tmp_path / "outbox", str(bad)) == 1
    assert not (tmp_path / "outbox" / "plan.json").exists()
    assert "too long" in capsys.readouterr().out


def test_outbox_is_ignored_by_git() -> None:
    assert "outbox/" in Path(".gitignore").read_text(encoding="utf-8").splitlines()
