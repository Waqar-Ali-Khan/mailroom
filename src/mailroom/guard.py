"""`mailroom guard`: check a Claude Code hook's tool call before an email goes out.

Claude Code runs a hook with the tool call as JSON on standard input:
{"tool_name": "send-email", "tool_input": {"to": ..., "cc": ..., "bcc": ...}}.
For the email tools, every to, cc and bcc address must pass the same recipient
rule `mailroom send` uses (mailer.check_recipient). Exit 2 tells Claude Code to
block the call and show Claude the reason; exit 0 lets it through.

A tool the guard does not know is let through: the guard only answers for
sending email, and other hooks and permissions cover everything else.
"""

import re
from typing import Any

from mailroom.mailer import SendRefused, check_recipient

SEND_ONE = "send-email"
SEND_BATCH = "send-batch-emails"
ADDRESS_FIELDS = ("to", "cc", "bcc")
ANGLE_ADDRESS = re.compile(r"<([^<>]+)>\s*$")


def short_name(tool_name: str) -> str:
    """Through an MCP server a tool is named mcp__<server>__<tool>: keep <tool>."""
    return tool_name.rpartition("__")[2]


def recipients(email: dict[str, Any]) -> list[str]:
    """Every to, cc and bcc address, whether given as one string or a list.
    "Sara Ali <sara.ali@gmail.com>" counts as sara.ali@gmail.com."""
    found: list[str] = []
    for field in ADDRESS_FIELDS:
        value = email.get(field)
        values = value if isinstance(value, list) else [value] if value else []
        for item in values:
            text = str(item).strip()
            match = ANGLE_ADDRESS.search(text)
            found.append(match.group(1).strip() if match else text)
    return found


def refusals(tool_name: str, tool_input: dict[str, Any]) -> list[str]:
    """One reason per address the recipient rule refuses; empty means let it through."""
    name = short_name(tool_name)
    if name == SEND_ONE:
        emails = [tool_input]
    elif name == SEND_BATCH:
        batch = tool_input.get("emails")
        emails = [e for e in batch if isinstance(e, dict)] if isinstance(batch, list) else []
        if not emails:
            return [f"Refusing {name}: it lists no emails to check."]
    else:
        return []
    problems: list[str] = []
    for email in emails:
        addresses = recipients(email)
        if not addresses:
            problems.append(f"Refusing {name}: an email has no recipient to check.")
        for address in addresses:
            try:
                check_recipient(address)
            except SendRefused as error:
                problems.append(str(error))
    return problems
