"""Step 16: failures. Clear messages, and a 4xx is never retried."""

import httpx
import pytest

from mailroom.commands import main
from mailroom.mailer import EmailNotFound, Mailer, Rejected, ServerDown, Settings

PRACTICE = Settings("http://localhost:4000", "re_practice")


@pytest.fixture(autouse=True)
def one_try(monkeypatch: pytest.MonkeyPatch) -> None:
    """These tests are about the messages; retrying is tested in test_retry.py.

    One try keeps the real "nothing on port 4999" tests quick on Windows,
    where refusing a local connection takes a few seconds.
    """
    monkeypatch.setattr("mailroom.mailer.MAX_TRIES", 1)


def always(status: int, body: dict[str, object], calls: list[httpx.Request]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(status, json=body)

    return httpx.MockTransport(handle)


def test_422_shows_the_servers_message_and_is_sent_once() -> None:
    calls: list[httpx.Request] = []
    body = {"statusCode": 422, "name": "validation_error", "message": "Missing required field: to"}
    mailer = Mailer(PRACTICE, transport=always(422, body, calls))
    with pytest.raises(Rejected) as info:
        mailer.send("delivered@resend.dev", "Hi", "text")
    assert "Missing required field: to" in str(info.value)
    assert len(calls) == 1


def test_404_says_the_id_is_unknown() -> None:
    body = {"statusCode": 404, "name": "not_found", "message": "Email not found"}
    mailer = Mailer(PRACTICE, transport=always(404, body, []))
    with pytest.raises(EmailNotFound) as info:
        mailer.fetch("no-such-id")
    assert "no-such-id" in str(info.value)
    assert "unknown" in str(info.value)


def test_401_explains_the_key() -> None:
    body = {"statusCode": 401, "name": "missing_api_key", "message": "Missing API key"}
    calls: list[httpx.Request] = []
    mailer = Mailer(PRACTICE, transport=always(401, body, calls))
    with pytest.raises(Rejected) as info:
        mailer.send("delivered@resend.dev", "Hi", "text")
    assert "RESEND_API_KEY" in str(info.value)
    assert len(calls) == 1


def test_no_server_says_how_to_start_it() -> None:
    # Nothing runs on port 4999: this is a real connection failure.
    mailer = Mailer(Settings("http://localhost:4999", "re_practice"))
    with pytest.raises(ServerDown) as info:
        mailer.send("delivered@resend.dev", "Hi", "text")
    message = str(info.value)
    assert "not running" in message
    assert "npx emulate@0.12.3 start --service resend" in message


def test_send_one_with_no_server_is_one_sentence_and_exit_2(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("RESEND_API_URL", "http://localhost:4999")
    assert main(["send-one", "issues/issue-01.md", "--to", "delivered@resend.dev"]) == 2
    _, err = capsys.readouterr()
    assert "not running" in err
    assert "Traceback" not in err


def test_fetch_command_with_unknown_id(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("RESEND_API_URL", "http://localhost:4999")
    # With no server, fetch also reports the server is down rather than crashing.
    assert main(["fetch", "no-such-id"]) == 2
    assert "not running" in capsys.readouterr().err
