"""Reading the parts of an issue file."""


def read_issue(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def header_value(issue_text: str, name: str) -> str | None:
    """Return the text after `Name:` on its header line, or None if there is no such line."""
    for line in issue_text.splitlines():
        if line.startswith(f"{name}:"):
            return line[len(name) + 1 :].strip()
    return None


def issue_body(issue_text: str) -> str:
    """Everything except the Subject and Preview header lines."""
    lines = issue_text.splitlines()
    return "\n".join(line for line in lines if not line.startswith(("Subject:", "Preview:")))
