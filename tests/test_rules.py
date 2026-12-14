"""Rules 2-5 from docs/email-rules.md, and the `check` command."""

from pathlib import Path

import pytest

from mailroom.checks import check_footer, check_greeting, check_issue, check_links, check_preview
from mailroom.commands import main

GOOD = Path("issues/issue-01.md").read_text(encoding="utf-8")


def test_the_real_issue_has_no_problems():
    assert check_issue(GOOD) == []


# Rule 2: Preview of 90 characters or fewer.


def test_preview_of_90_is_fine():
    assert check_preview("Subject: Hi\nPreview: " + "p" * 90 + "\n") == []


def test_preview_of_91_is_a_problem():
    problems = check_preview("Subject: Hi\nPreview: " + "p" * 91 + "\n")
    assert len(problems) == 1
    assert "too long" in problems[0]


def test_missing_preview_is_a_problem():
    problems = check_preview("Subject: Hi\n\nHi {{first_name}},\n")
    assert len(problems) == 1
    assert "missing" in problems[0]


# Rule 3: greet the reader with {{first_name}}.


def test_greeting_without_first_name_is_a_problem():
    text = GOOD.replace("Hi {{first_name}},", "Hi there,")
    assert len(check_greeting(text)) == 1


# Rule 4: exactly one main link.


def test_two_links_is_a_problem():
    text = GOOD.replace(
        "[Join The Steep Club](https://kettlebird.example/steep-club)",
        "[Join](https://kettlebird.example/steep-club) or [read more](https://kettlebird.example/blog)",
    )
    problems = check_links(text)
    assert len(problems) == 1
    assert "2 links" in problems[0]


def test_http_link_still_counts_as_a_link():
    text = GOOD.replace(
        "[Join The Steep Club](https://kettlebird.example/steep-club)",
        "[Join](https://kettlebird.example/steep-club) [old](http://kettlebird.example/old)",
    )
    assert "2 links" in check_links(text)[0]


def test_no_link_is_a_problem():
    text = GOOD.replace("[Join The Steep Club](https://kettlebird.example/steep-club)", "Join soon.")
    assert "0 links" in check_links(text)[0]


# Rule 5: the two-line footer at the end.


def test_missing_footer_is_a_problem():
    text = GOOD.split("You're getting this because")[0]
    assert len(check_footer(text)) >= 1


def test_footer_without_unsubscribe_is_a_problem():
    text = GOOD.replace("Unsubscribe: {{unsubscribe_url}}", "")
    assert len(check_footer(text)) == 1


# The `check` command.


def test_check_command_prints_ok_and_exits_0(capsys):
    assert main(["check", "issues/issue-01.md"]) == 0
    assert capsys.readouterr().out.strip() == "OK"


def test_check_command_prints_each_problem_and_exits_1(tmp_path, capsys):
    bad = tmp_path / "bad.md"
    bad.write_text(
        GOOD.replace("Subject: The Steep Club opens Monday", "Subject: " + "s" * 51).replace(
            "Hi {{first_name}},", "Hi there,"
        ),
        encoding="utf-8",
    )
    assert main(["check", str(bad)]) == 1
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 2
    assert any("too long" in line for line in lines)


@pytest.mark.parametrize("name", ["Subject", "Preview"])
def test_check_issue_reports_missing_headers(name):
    text = "\n".join(line for line in GOOD.splitlines() if not line.startswith(f"{name}:"))
    assert any("missing" in p for p in check_issue(text))
