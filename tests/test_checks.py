from mailroom.checks import check_subject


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


# Step 7: length means Python's len() (code points), recorded in AGENTS.md.
EMOJI_SUBJECT = "\U0001f44d\U0001f3fd Thanks for joining"  # thumbs up + skin tone


def test_length_means_python_len():
    # A reader sees 20 characters; len() counts 21; UTF-8 is 27 bytes. We use len().
    assert len(EMOJI_SUBJECT) == 21


def test_emoji_subject_at_50_by_len_is_fine():
    subject = EMOJI_SUBJECT + "!" * (50 - len(EMOJI_SUBJECT))
    assert check_subject(issue_with_subject(f"Subject: {subject}")) == []


def test_emoji_subject_at_51_by_len_is_too_long():
    subject = EMOJI_SUBJECT + "!" * (51 - len(EMOJI_SUBJECT))
    assert "too long" in check_subject(issue_with_subject(f"Subject: {subject}"))[0]


def test_real_issue_subject_is_fine():
    with open("issues/issue-01.md", encoding="utf-8") as f:
        assert check_subject(f.read()) == []
