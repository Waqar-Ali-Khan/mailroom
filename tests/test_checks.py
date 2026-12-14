from mailroom import check_subject


def issue_with_subject(subject_line):
    return f"{subject_line}\nPreview: A short preview.\n\nHi {{{{first_name}}}},\n"


# Rule 1: a Subject line of 50 characters or fewer.


def test_normal_subject_is_fine():
    assert check_subject(issue_with_subject("Subject: The Steep Club opens Monday")) == []


def test_subject_of_exactly_50_is_fine():
    assert check_subject(issue_with_subject("Subject: " + "a" * 50)) == []


def test_subject_of_51_is_one_too_long_problem():
    problems = check_subject(issue_with_subject("Subject: " + "a" * 51))
    assert len(problems) == 1
    assert "too long" in problems[0]


def test_empty_subject_is_a_problem():
    problems = check_subject(issue_with_subject("Subject:"))
    assert len(problems) == 1
    assert "empty" in problems[0]


def test_spaces_only_subject_is_a_problem():
    problems = check_subject(issue_with_subject("Subject:      "))
    assert len(problems) == 1
    assert "empty" in problems[0]


def test_no_subject_line_is_one_missing_problem():
    problems = check_subject("Preview: A short preview.\n\nHi {{first_name}},\n")
    assert len(problems) == 1
    assert "missing" in problems[0]


def test_real_issue_subject_is_fine():
    with open("issues/issue-01.md", encoding="utf-8") as f:
        assert check_subject(f.read()) == []
