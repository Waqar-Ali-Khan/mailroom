"""The rules in docs/email-rules.md. Each check returns a list of problems (empty = fine)."""

import re

from mailroom.issue import LINK_PATTERN, header_value, issue_body

SUBJECT_LIMIT = 50
PREVIEW_LIMIT = 90
FOOTER_START = ("You're getting this because", "You’re getting this because")
FOOTER_UNSUBSCRIBE = "Unsubscribe: {{unsubscribe_url}}"


def check_subject(issue_text: str) -> list[str]:
    """Rule 1: a Subject line of 50 characters or fewer."""
    subject = header_value(issue_text, "Subject")
    if subject is None:
        return ["Subject is missing: the issue must start with a 'Subject:' line"]
    if subject == "":
        return ["Subject is empty"]
    if len(subject) > SUBJECT_LIMIT:
        return [f"Subject is too long: {len(subject)} characters (limit {SUBJECT_LIMIT})"]
    return []


def check_preview(issue_text: str) -> list[str]:
    """Rule 2: a Preview line of 90 characters or fewer."""
    preview = header_value(issue_text, "Preview")
    if preview is None:
        return ["Preview is missing: add a 'Preview:' line after the subject"]
    if preview == "":
        return ["Preview is empty"]
    if len(preview) > PREVIEW_LIMIT:
        return [f"Preview is too long: {len(preview)} characters (limit {PREVIEW_LIMIT})"]
    return []


def check_greeting(issue_text: str) -> list[str]:
    """Rule 3: greet the reader with {{first_name}}."""
    if "{{first_name}}" not in issue_body(issue_text):
        return ["Greeting is missing: the body must use {{first_name}}"]
    return []


def check_links(issue_text: str) -> list[str]:
    """Rule 4: exactly one main link, and it is https. http:// counts as a link
    too, and is a problem of its own: two links, one http, is two problems."""
    links = LINK_PATTERN.findall(issue_body(issue_text))
    problems: list[str] = []
    if len(links) != 1:
        problems.append(f"Links: found {len(links)} links, expected exactly 1")
    for link in links:
        if not link.lower().startswith("https://"):
            problems.append(f"Link is not https: {link} (use https://)")
    return problems


def check_footer(issue_text: str) -> list[str]:
    """Rule 5: the issue ends with the two-line footer."""
    lines = [line.strip() for line in issue_text.splitlines() if line.strip()]
    problems: list[str] = []
    if len(lines) < 2 or not lines[-2].startswith(FOOTER_START):
        problems.append("Footer is missing: the second-to-last line must start \"You're getting this because\"")
    if not lines or FOOTER_UNSUBSCRIBE not in lines[-1]:
        problems.append(f"Footer is missing the unsubscribe line: the last line must contain {FOOTER_UNSUBSCRIBE}")
    return problems


def normalize(text: str) -> str:
    """Lower case, letters and digits only, single spaces: for comparing wording."""
    return " ".join(re.sub(r"[\W_]", " ", text.lower()).split())


def check_preview_not_subject(issue_text: str) -> list[str]:
    """Rule 6: the preview must not repeat the subject (inbox shows both side by side)."""
    subject = header_value(issue_text, "Subject")
    preview = header_value(issue_text, "Preview")
    if not subject or not preview:
        return []  # rules 1 and 2 already report a missing or empty line
    # Pad with spaces so only whole words match: "Hi" is not inside "this".
    if f" {normalize(subject)} " in f" {normalize(preview)} ":
        return ["Preview repeats the subject: use the preview to say something new"]
    return []


def check_issue(issue_text: str) -> list[str]:
    """Run every rule; return all problems in rule order."""
    return (
        check_subject(issue_text)
        + check_preview(issue_text)
        + check_greeting(issue_text)
        + check_links(issue_text)
        + check_footer(issue_text)
        + check_preview_not_subject(issue_text)
    )
