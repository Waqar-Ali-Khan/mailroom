"""Step 18: the official resend package, pointed at the practice server."""

from typing import Any

import pytest
import resend
from resend.exceptions import ResendError

from mailroom.mailer import FROM_ADDRESS, Rejected, SendRefused, ServerDown, Settings
from mailroom.sdk import send_with_sdk

PRACTICE = Settings("http://localhost:4000", "re_practice")


@pytest.fixture
def captured(monkeypatch: pytest.MonkeyPatch) -> list[tuple[Any, Any]]:
    calls: list[tuple[Any, Any]] = []

    def fake_send(params: Any, options: Any = None) -> dict[str, str]:
        calls.append((params, options))
        return {"id": "sdk-1"}

    monkeypatch.setattr(resend.Emails, "send", fake_send)
    return calls


def test_sdk_is_pointed_at_the_practice_server(captured: list[tuple[Any, Any]]) -> None:
    result = send_with_sdk(PRACTICE, "delivered@resend.dev", "Hi", "text", idempotency_key="issue-01/x")
    assert result.id == "sdk-1"
    assert resend.api_url == "http://localhost:4000"
    assert resend.api_key == "re_practice"
    params, options = captured[0]
    assert params == {"from": FROM_ADDRESS, "to": ["delivered@resend.dev"], "subject": "Hi", "text": "text"}
    assert options == {"idempotency_key": "issue-01/x"}


def test_sdk_path_keeps_our_guards(captured: list[tuple[Any, Any]]) -> None:
    with pytest.raises(SendRefused):
        send_with_sdk(PRACTICE, "sara.ali@gmail.com", "Hi", "text")
    with pytest.raises(SendRefused):
        send_with_sdk(Settings("https://api.resend.com", "re_x"), "delivered@resend.dev", "Hi", "text")
    assert captured == []


def raising(error: ResendError) -> Any:
    def fake_send(params: Any, options: Any = None) -> Any:
        raise error

    return fake_send


def test_sdk_no_connection_becomes_server_down(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(resend.Emails, "send", raising(ResendError(500, "HttpClientError", "Request failed", "")))
    with pytest.raises(ServerDown):
        send_with_sdk(PRACTICE, "delivered@resend.dev", "Hi", "text")


def test_sdk_409_becomes_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    error = ResendError(409, "invalid_idempotent_request", "The idempotency key was used with a different request", "")
    monkeypatch.setattr(resend.Emails, "send", raising(error))
    with pytest.raises(Rejected) as info:
        send_with_sdk(PRACTICE, "delivered@resend.dev", "Hi", "text")
    assert "409" in str(info.value)
