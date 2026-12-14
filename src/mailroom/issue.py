"""Reading the parts of an issue file."""

import re
from dataclasses import dataclass

LINK_PATTERN = re.compile(r"https?://[^\s)\]>]+")
HEADER_NAMES = ("Subject", "Preview")


def read_issue(path: str) -> str:
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def header_value(issue_text: str, name: str) -> str | None:
    """Return the text after `Name:` on its header line, or None if there is no such line."""
    for line in issue_text.splitlines():
        if line.startswith(f"{name}:"):
            return line[len(name) + 1 :].strip()
    return None


def issue_body(issue_text: str) -> str:
    """Everything except the Subject and Preview header lines."""
    prefixes = tuple(f"{name}:" for name in HEADER_NAMES)
    lines = issue_text.splitlines()
    return "\n".join(line for line in lines if not line.startswith(prefixes)).strip("\n")


@dataclass(frozen=True)
class Issue:
    """One newsletter issue: its subject, preview and body."""

    subject: str | None
    preview: str | None
    body: str

    @classmethod
    def from_text(cls, issue_text: str) -> "Issue":
        return cls(
            subject=header_value(issue_text, "Subject"),
            preview=header_value(issue_text, "Preview"),
            body=issue_body(issue_text),
        )

    @property
    def links(self) -> list[str]:
        """Every http:// or https:// link in the body, in order."""
        return LINK_PATTERN.findall(self.body)

    def personalize(self, first_name: str) -> str:
        """The body with {{first_name}} filled in. Other placeholders are left alone."""
        return self.body.replace("{{first_name}}", first_name)


def load_issue(path: str) -> Issue:
    return Issue.from_text(read_issue(path))
