"""Step 25: `mailroom guard` checks a Claude Code hook's tool call before an email goes out."""

import io
import json

import pytest

from mailroom.commands import main
from mailroom.guard import recipients, refusals


def run_guard(payload: object, monkeypatch: pytest.MonkeyPatch) -> int:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    monkeypatch.setattr("sys.stdin", io.StringIO(text))
    return main(["guard"])


def hook(tool_name: str, tool_input: dict[str, object]) -> dict[str, object]:
    """The shape Claude Code sends to a PreToolUse hook on standard input."""
    return {"hook_event_name": "PreToolUse", "tool_name": tool_name, "tool_input": tool_input}


BOM = "\ufeff"  # written as an escape so it can be seen
SEND = {"from": "studio@resend.dev", "subject": "Hello", "text": "Hi"}


# The three cases the brief names.


def test_gmail_recipient_exits_2_with_a_reason(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_guard(hook("send-email", {**SEND, "to": "sara.ali@gmail.com"}), monkeypatch) == 2
    out, err = capsys.readouterr()
    assert "sara.ali@gmail.com" in err
    assert "@example.com or @resend.dev" in err
    assert out == ""


def test_practice_recipient_exits_0(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_guard(hook("send-email", {**SEND, "to": "delivered@resend.dev"}), monkeypatch) == 0
    assert capsys.readouterr().err == ""


def test_another_tool_exits_0(monkeypatch: pytest.MonkeyPatch) -> None:
    assert run_guard(hook("Write", {"file_path": "notes.md", "content": "to: sara.ali@gmail.com"}), monkeypatch) == 0


# Every address is checked: to, cc and bcc, single or list, in a batch too.


def test_cc_and_bcc_are_checked(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    tool_input = {**SEND, "to": "delivered@resend.dev", "cc": ["ok@example.com"], "bcc": "sara.ali@gmail.com"}
    assert run_guard(hook("send-email", tool_input), monkeypatch) == 2
    assert "sara.ali@gmail.com" in capsys.readouterr().err


def test_each_bad_address_is_named_once_per_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tool_input = {**SEND, "to": ["sara.ali@gmail.com", "tom@yahoo.com", "delivered@resend.dev"]}
    assert run_guard(hook("send-email", tool_input), monkeypatch) == 2
    lines = capsys.readouterr().err.strip().splitlines()
    assert len(lines) == 2
    assert "sara.ali@gmail.com" in lines[0] and "tom@yahoo.com" in lines[1]


def test_batch_checks_every_email(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    emails = [{**SEND, "to": "delivered@resend.dev"}, {**SEND, "to": "omar@gmail.com"}]
    assert run_guard(hook("send-batch-emails", {"emails": emails}), monkeypatch) == 2
    assert "omar@gmail.com" in capsys.readouterr().err


def test_batch_of_practice_addresses_exits_0(monkeypatch: pytest.MonkeyPatch) -> None:
    emails = [{**SEND, "to": "delivered@resend.dev"}, {**SEND, "to": ["a@example.com"], "cc": "b@example.com"}]
    assert run_guard(hook("send-batch-emails", {"emails": emails}), monkeypatch) == 0


def test_mcp_tool_names_are_recognised(monkeypatch: pytest.MonkeyPatch) -> None:
    """Through an MCP server the tool is named mcp__<server>__send-email."""
    assert run_guard(hook("mcp__resend__send-email", {**SEND, "to": "sara.ali@gmail.com"}), monkeypatch) == 2


def test_display_names_are_looked_through() -> None:
    assert recipients({"to": "Sara Ali <sara.ali@gmail.com>"}) == ["sara.ali@gmail.com"]


def test_a_send_with_no_recipient_is_refused() -> None:
    """Nothing to check means nothing proven safe: refuse rather than wave it through."""
    assert refusals("send-email", {**SEND}) != []


# When the guard cannot read its input, it refuses (exit 2) with one sentence.


def test_input_that_is_not_json_exits_2(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_guard("not json", monkeypatch) == 2
    assert len(capsys.readouterr().err.strip().splitlines()) == 1


def test_input_with_a_bom_is_read(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Windows PowerShell puts a UTF-8 BOM in front of piped text (AGENTS.md: utf-8-sig)."""
    payload = json.dumps(hook("send-email", {**SEND, "to": "sara.ali@gmail.com"}))
    assert run_guard(BOM + payload, monkeypatch) == 2
    assert "Refusing to send to sara.ali@gmail.com" in capsys.readouterr().err


def test_raw_bytes_with_a_bom_are_read(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = json.dumps(hook("send-email", {**SEND, "to": "delivered@resend.dev"})).encode("utf-8")
    stdin = io.TextIOWrapper(io.BytesIO(b"\xef\xbb\xbf" + payload + b"\r\n"), encoding="cp1252")
    monkeypatch.setattr("sys.stdin", stdin)
    assert main(["guard"]) == 0


@pytest.mark.parametrize(
    "to",
    [
        "sara.ali@gmail.com, delivered@resend.dev",
        "sara.ali@gmail.com; delivered@resend.dev",
        "Sara Ali <sara.ali@gmail.com>, Ops <delivered@resend.dev>",
        ["ok@example.com", "sara.ali@gmail.com,delivered@resend.dev"],
    ],
    ids=["comma", "semicolon", "display-names", "inside-a-list"],
)
def test_several_addresses_in_one_string_are_each_checked(
    to: object, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Review of #9: "gmail, resend.dev" must not pass as one address ending in @resend.dev."""
    assert run_guard(hook("send-email", {**SEND, "to": to}), monkeypatch) == 2
    assert "Refusing to send to sara.ali@gmail.com" in capsys.readouterr().err


def test_an_address_hiding_another_at_sign_is_refused() -> None:
    """Whatever is left after splitting must be one plain address."""
    assert refusals("send-email", {"to": "sara.ali@gmail.com delivered@resend.dev"}) != []


def test_comma_separated_practice_addresses_exit_0(monkeypatch: pytest.MonkeyPatch) -> None:
    assert run_guard(hook("send-email", {**SEND, "to": "a@example.com, delivered@resend.dev"}), monkeypatch) == 0
