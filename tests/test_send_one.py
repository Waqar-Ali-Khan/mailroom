"""Step 15: send one email. These tests never need the practice server."""

import json

import httpx
import pytest

from mailroom.mailer import (
    FROM_ADDRESS,
    Mailer,
    SendRefused,
    Settings,
    check_api_url,
    check_recipient,
)


def fake_server(requests: list[httpx.Request]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "POST" and request.url.path == "/emails":
            return httpx.Response(200, json={"id": "email-1"})
        if request.method == "GET" and request.url.path == "/emails/email-1":
            return httpx.Response(200, json={"id": "email-1", "to": ["delivered@resend.dev"], "status": "delivered"})
        return httpx.Response(404, json={"statusCode": 404, "name": "not_found", "message": "Email not found"})

    return httpx.MockTransport(handle)


def test_settings_default_to_the_practice_server(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RESEND_API_URL", raising=False)
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    s = Settings.from_env()
    assert s.api_url == "http://localhost:4000"
    assert s.api_key == "re_practice"


def test_settings_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RESEND_API_URL", "http://127.0.0.1:4100")
    monkeypatch.setenv("RESEND_API_KEY", "re_other")
    s = Settings.from_env()
    assert (s.api_url, s.api_key) == ("http://127.0.0.1:4100", "re_other")


@pytest.mark.parametrize("url", ["http://localhost:4000", "http://127.0.0.1:4000", "http://[::1]:4000"])
def test_localhost_urls_are_allowed(url: str) -> None:
    check_api_url(url)


@pytest.mark.parametrize("url", ["https://api.resend.com", "http://example.com:4000", "http://localhost.evil.com"])
def test_non_localhost_urls_are_refused(url: str) -> None:
    with pytest.raises(SendRefused):
        check_api_url(url)


@pytest.mark.parametrize("to", ["delivered@resend.dev", "ayesha.khan@example.com", "X@Example.com"])
def test_practice_recipients_are_allowed(to: str) -> None:
    check_recipient(to)


@pytest.mark.parametrize("to", ["sara.ali@gmail.com", "someone@resend.dev.evil.com", "no-at-sign", "a@example.co"])
def test_other_recipients_are_refused(to: str) -> None:
    with pytest.raises(SendRefused):
        check_recipient(to)


def test_send_posts_the_right_request() -> None:
    seen: list[httpx.Request] = []
    mailer = Mailer(Settings("http://localhost:4000", "re_practice"), transport=fake_server(seen))
    result = mailer.send("delivered@resend.dev", "Hello", "Hi there")
    assert (result.status, result.id) == (200, "email-1")
    request = seen[0]
    assert request.url == "http://localhost:4000/emails"
    assert request.headers["Authorization"] == "Bearer re_practice"
    assert json.loads(request.content) == {
        "from": FROM_ADDRESS,
        "to": "delivered@resend.dev",
        "subject": "Hello",
        "text": "Hi there",
    }


def test_send_refuses_a_bad_recipient_before_any_request() -> None:
    seen: list[httpx.Request] = []
    mailer = Mailer(Settings("http://localhost:4000", "re_practice"), transport=fake_server(seen))
    with pytest.raises(SendRefused):
        mailer.send("sara.ali@gmail.com", "Hello", "Hi")
    assert seen == []


def test_mailer_refuses_a_real_server_url() -> None:
    with pytest.raises(SendRefused):
        Mailer(Settings("https://api.resend.com", "re_practice"))


def test_send_one_command_refuses_a_real_address(capsys: pytest.CaptureFixture[str]) -> None:
    from mailroom.commands import main

    assert main(["send-one", "issues/issue-01.md", "--to", "sara.ali@gmail.com"]) == 2
    assert "Refusing" in capsys.readouterr().err


def test_send_one_command_refuses_a_real_server(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from mailroom.commands import main

    monkeypatch.setenv("RESEND_API_URL", "https://api.resend.com")
    assert main(["send-one", "issues/issue-01.md", "--to", "delivered@resend.dev"]) == 2
    assert "only a practice server" in capsys.readouterr().err


def test_fetch_returns_the_stored_email() -> None:
    mailer = Mailer(Settings("http://localhost:4000", "re_practice"), transport=fake_server([]))
    assert mailer.fetch("email-1")["status"] == "delivered"
