"""Step 13: errors as design."""

from pathlib import Path

import pytest

from mailroom.commands import main

HEADER = "first_name,last_name,email,group,joined_on,consent\n"


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def test_missing_file_is_one_plain_sentence_and_exit_2(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err = run(capsys, "import", "data/no-such-file.csv")
    assert code == 2
    assert "Traceback" not in out + err
    assert len(err.strip().splitlines()) == 1
    assert "no-such-file.csv" in err


def test_wrong_columns_is_one_plain_sentence_and_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "bad.csv"
    bad.write_text("name,mail\nMaria,maria@example.com\n", encoding="utf-8")
    code, out, err = run(capsys, "import", str(bad))
    assert code == 2
    assert len(err.strip().splitlines()) == 1
    assert "columns" in err


def test_new_signups_reports_2_good_and_6_problems(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "import", "data/new-signups.csv", "--run-date", "2026-11-20")
    assert code == 1
    assert out.strip().splitlines()[-1] == "2 good subscribers, 6 problems"


def test_each_problem_names_its_row_and_field(capsys: pytest.CaptureFixture[str]) -> None:
    _, out, _ = run(capsys, "import", "data/new-signups.csv", "--run-date", "2026-11-20")
    rejected = [line for line in out.splitlines() if line.startswith("rejected")]
    assert len(rejected) == 6
    assert "rejected Omar Farooq: email:" in out and "(row 3)" in rejected[0]
    assert any("Hana Sato: joined_on:" in line and "(row 6)" in line for line in rejected)


def test_a_clean_file_exits_0(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "import", "data/subscribers.csv", "--run-date", "2026-11-20")
    assert code == 0
    assert out.strip().splitlines()[-1] == "24 good subscribers, 0 problems"


def test_strict_stops_at_the_first_problem(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "import", "data/new-signups.csv", "--run-date", "2026-11-20", "--strict")
    assert code == 1
    rejected = [line for line in out.splitlines() if line.startswith("rejected")]
    assert len(rejected) == 1 and "Omar Farooq" in rejected[0]
    assert "stopped at the first problem" in out
    assert out.strip().splitlines()[-1] == "1 good subscriber, 1 problem"


def test_csv_saved_by_excel_with_a_bom_still_reads(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Excel and Notepad on Windows often start UTF-8 files with an invisible BOM.
    csv_file = tmp_path / "excel.csv"
    csv_file.write_text(
        HEADER + "Maria,Lopez,maria.lopez@example.com,tea-curious,2026-11-02,waitlist form\n", encoding="utf-8-sig"
    )
    code, out, _ = run(capsys, "import", str(csv_file), "--run-date", "2026-11-20")
    assert code == 0
    assert "accepted Maria Lopez" in out


def test_issue_saved_with_a_bom_still_checks(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    issue = tmp_path / "issue.md"
    issue.write_text(Path("issues/issue-01.md").read_text(encoding="utf-8"), encoding="utf-8-sig")
    code, out, _ = run(capsys, "check", str(issue))
    assert (code, out.strip()) == (0, "OK")


def test_bad_date_in_subscribers_is_reported_not_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "subs.csv"
    bad.write_text(HEADER + "Jonas,Berg,jonas.berg@example.com,daily-drinkers,2026-02-30,waitlist form\n", "utf-8")
    code, out, err = run(capsys, "subscribers", "--subscribers", str(bad))
    assert code == 1
    assert "Traceback" not in out + err
    assert "row 2" in err and "joined_on" in err
