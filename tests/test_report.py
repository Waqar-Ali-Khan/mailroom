"""Step 19: the send log (outbox/sent.json) and `mailroom report`."""

import json
from pathlib import Path

import pytest

from mailroom.batch import BatchReport, Outcome
from mailroom.commands import main
from mailroom.report import build_report, read_sent, write_sent
from mailroom.subscribers import load_subscribers


def all_sent() -> list[Outcome]:
    return [Outcome(s.email, "sent", id=f"id-{i}") for i, s in enumerate(load_subscribers())]


def test_sent_json_has_id_recipient_and_status(tmp_path: Path) -> None:
    write_sent(all_sent(), tmp_path)
    entries = json.loads((tmp_path / "sent.json").read_text(encoding="utf-8"))
    assert len(entries) == 24
    assert entries[0] == {"id": "id-0", "recipient": "ayesha.khan@example.com", "status": "sent"}


def test_a_failure_keeps_its_reason(tmp_path: Path) -> None:
    write_sent([Outcome("tom.becker@example.com", "failed", error="The server rejected the email (422): bad")], tmp_path)
    entry = read_sent(tmp_path)[0]
    assert entry["status"] == "failed"
    assert entry["id"] is None
    assert "422" in str(entry["error"])


def test_report_counts_8_per_group_for_24_subscribers(tmp_path: Path) -> None:
    write_sent(all_sent(), tmp_path)
    report = build_report(read_sent(tmp_path), load_subscribers())
    assert report.sent == 24
    assert report.by_group == {"daily-drinkers": 8, "gift-buyers": 8, "tea-curious": 8}
    assert report.failures == []


def test_report_lists_failures(tmp_path: Path) -> None:
    outcomes = all_sent()
    outcomes[1] = Outcome("tom.becker@example.com", "failed", error="The server had a problem (503): busy")
    write_sent(outcomes, tmp_path)
    report = build_report(read_sent(tmp_path), load_subscribers())
    assert report.sent == 23
    assert report.by_group["gift-buyers"] == 7
    assert [f["recipient"] for f in report.failures] == ["tom.becker@example.com"]


def test_report_command_prints_groups(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_sent(all_sent(), tmp_path)
    assert main(["report", "--outbox", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "Sent: 24 of 24" in out
    for group in ("daily-drinkers: 8", "gift-buyers: 8", "tea-curious: 8"):
        assert group in out
    assert "Failures: none" in out


def test_report_command_exits_1_on_failures(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_sent([Outcome("tom.becker@example.com", "failed", error="boom")], tmp_path)
    assert main(["report", "--outbox", str(tmp_path)]) == 1
    assert "tom.becker@example.com: boom" in capsys.readouterr().out


def test_report_without_a_send_log_is_one_sentence(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["report", "--outbox", str(tmp_path)]) == 2
    err = capsys.readouterr().err
    assert len(err.strip().splitlines()) == 1
    assert "mailroom send" in err


@pytest.mark.parametrize(
    "content",
    [
        "",
        "{not json",
        '[{"id": "e1", "recipient": "tom.becker@example.com"}]',
        '{"id": "e1"}',
        '[{"id": "e1", "recipient": 5, "status": "sent"}]',
        '[{"id": "e1", "recipient": "tom.becker@example.com", "status": ["sent"]}]',
    ],
    ids=["empty", "not-json", "entry-missing-status", "not-a-list", "recipient-not-text", "status-not-text"],
)
def test_report_with_a_damaged_send_log_is_one_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    (tmp_path / "sent.json").write_text(content, encoding="utf-8")
    assert main(["report", "--outbox", str(tmp_path)]) == 2
    err = capsys.readouterr().err
    assert len(err.strip().splitlines()) == 1
    assert "damaged" in err
    assert "mailroom send" in err


def test_report_with_a_send_log_that_is_not_utf8_is_one_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "sent.json").write_bytes(b"\xff\xfe[\x00")  # saved as UTF-16 by some Windows tool
    assert main(["report", "--outbox", str(tmp_path)]) == 2
    err = capsys.readouterr().err
    assert len(err.strip().splitlines()) == 1
    assert "damaged" in err


def test_send_still_prints_the_summary_when_the_log_cannot_be_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The emails have already gone: say so, then say in one sentence the log was not written."""

    async def pretend_send(plan: list[object], *args: object, **kwargs: object) -> BatchReport:
        return BatchReport([Outcome("ayesha.khan@example.com", "sent", id="e1")] * len(plan), 0.1)

    monkeypatch.setattr("mailroom.commands.send_all", pretend_send)
    not_a_folder = tmp_path / "outbox"
    not_a_folder.write_text("I am a file, not a folder", encoding="utf-8")
    code = main(["send", "issues/issue-01.md", "--run-date", "2026-12-07", "--outbox", str(not_a_folder)])
    out, err = capsys.readouterr()
    assert code == 1
    assert "Sent 24 of 24" in out
    assert len(err.strip().splitlines()) == 1
    assert "could not be written" in err


def test_report_with_a_missing_subscribers_file_is_one_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_sent([Outcome("tom.becker@example.com", "sent", id="e1")], tmp_path)
    assert main(["report", "--outbox", str(tmp_path), "--subscribers", str(tmp_path / "nope.csv")]) == 2
    err = capsys.readouterr().err
    assert len(err.strip().splitlines()) == 1
