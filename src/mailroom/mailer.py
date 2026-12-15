"""Talking to the practice mail server (a Resend look-alike) over HTTP.

Two guards make it impossible to email real people from here:
the server must be on this machine, and every recipient must be at
@example.com or @resend.dev.

Retry rule: retry only when trying again can help (no connection, a
timeout, 429 Too Many Requests, or a 5xx), at most 3 tries with growing
waits. Never retry any other 4xx. Every send carries an idempotency key
built from the issue and the recipient, so a retry can never send twice.

This is sending code: a change here needs a code owner's approval
(see .github/CODEOWNERS).
"""

import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

FROM_ADDRESS = "onboarding@resend.dev"
DEFAULT_API_URL = "http://localhost:4000"
DEFAULT_API_KEY = "re_practice"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
ALLOWED_DOMAINS = ("example.com", "resend.dev")
START_SERVER = "npx emulate@0.12.3 start --service resend"

MAX_TRIES = 3
FIRST_WAIT = 0.5  # seconds; doubles before each further try: 0.5, 1.0


class SendRefused(Exception):
    """A guard stopped the send before any request was made."""


class SendFailed(Exception):
    """The request was made but did not succeed. The message is one plain sentence."""


class Rejected(SendFailed):
    """The server said no (4xx other than 429). Never retry."""


class EmailNotFound(Rejected):
    """GET /emails/{id} returned 404."""


class RateLimited(SendFailed):
    """429: the server wants us to slow down. Worth retrying after a wait."""


class ServerDown(SendFailed):
    """No connection to the practice server. Worth retrying."""


class ServerTrouble(SendFailed):
    """The server failed (5xx) or was too slow. Worth retrying."""


RETRYABLE: tuple[type[SendFailed], ...] = (ServerDown, ServerTrouble, RateLimited)


@dataclass(frozen=True)
class Settings:
    api_url: str
    api_key: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            api_url=os.environ.get("RESEND_API_URL", DEFAULT_API_URL).rstrip("/"),
            api_key=os.environ.get("RESEND_API_KEY", DEFAULT_API_KEY),
        )


@dataclass(frozen=True)
class SendResult:
    status: int
    id: str


def check_api_url(url: str) -> None:
    """Refuse any server that is not on this machine."""
    host = urlparse(url).hostname
    if host not in LOCAL_HOSTS:
        raise SendRefused(f"Refusing to send to {url}: only a practice server on this machine is allowed.")


def check_recipient(address: str) -> None:
    """Refuse anyone not at @example.com or @resend.dev."""
    domain = address.rpartition("@")[2].lower() if "@" in address else ""
    if domain not in ALLOWED_DOMAINS:
        raise SendRefused(
            f"Refusing to send to {address}: practice sends go only to @example.com or @resend.dev addresses."
        )


def idempotency_key(issue_path: str, recipient: str) -> str:
    """One key per (issue, recipient): e.g. issue-01/ayesha.khan@example.com."""
    return f"{Path(issue_path).stem}/{recipient.lower()}"


def wait_before_try(try_number: int, first_wait: float = FIRST_WAIT) -> float:
    """Wait before try 2 is first_wait, before try 3 twice that, and so on."""
    return first_wait * 2 ** (try_number - 2)


def server_message(response: httpx.Response) -> str:
    try:
        return str(response.json().get("message") or response.reason_phrase)
    except ValueError:
        return response.text.strip() or response.reason_phrase


def raise_for_problem(response: httpx.Response, email_id: str | None = None) -> None:
    """Turn a failed response into one clear SendFailed."""
    status = response.status_code
    if status < 400:
        return
    message = server_message(response)
    if status == 429:
        raise RateLimited(f"The server is rate limiting us (429): {message}")
    if status == 404 and email_id is not None:
        raise EmailNotFound(f"The email id {email_id} is unknown to the practice server ({message}).")
    if status in (401, 403):
        # The practice server ignores the key; the real service answers 401.
        raise Rejected(f"The server refused the API key ({status}: {message}). Check RESEND_API_KEY.")
    if status < 500:
        raise Rejected(f"The server rejected the email ({status}): {message}")
    raise ServerTrouble(f"The server had a problem ({status}): {message}")


def connection_problem(error: httpx.TransportError, api_url: str) -> SendFailed:
    if isinstance(error, httpx.TimeoutException):
        return ServerTrouble(f"The practice mail server at {api_url} did not answer in time.")
    return ServerDown(
        f"The practice mail server is not running at {api_url}. Start it in another terminal with: {START_SERVER}"
    )


def email_json(to: str, subject: str, text: str) -> dict[str, str]:
    return {"from": FROM_ADDRESS, "to": to, "subject": subject, "text": text}


class Mailer:
    """A small hand-written client for POST /emails and GET /emails/{id}."""

    def __init__(
        self,
        settings: Settings,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], object] = time.sleep,
        first_wait: float = FIRST_WAIT,
    ) -> None:
        check_api_url(settings.api_url)
        self.settings = settings
        self.sleep = sleep
        self.first_wait = first_wait
        self.client = httpx.Client(
            base_url=settings.api_url,
            headers={"Authorization": f"Bearer {settings.api_key}"},
            timeout=10.0,
            transport=transport,
        )

    def attempt(self, method: str, path: str, email_id: str | None = None, **kwargs: Any) -> httpx.Response:
        """One try: a response, or a SendFailed."""
        try:
            response = self.client.request(method, path, **kwargs)
        except httpx.TransportError as error:
            raise connection_problem(error, self.settings.api_url) from None
        raise_for_problem(response, email_id=email_id)
        return response

    def with_retry(self, method: str, path: str, email_id: str | None = None, **kwargs: Any) -> httpx.Response:
        for try_number in range(1, MAX_TRIES + 1):
            try:
                return self.attempt(method, path, email_id=email_id, **kwargs)
            except RETRYABLE:
                if try_number == MAX_TRIES:
                    raise
                self.sleep(wait_before_try(try_number + 1, self.first_wait))
        raise AssertionError("unreachable")

    def send(self, to: str, subject: str, text: str, idempotency_key: str | None = None) -> SendResult:
        check_recipient(to)
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else {}
        response = self.with_retry("POST", "/emails", json=email_json(to, subject, text), headers=headers)
        return SendResult(response.status_code, response.json()["id"])

    def fetch(self, email_id: str) -> dict[str, Any]:
        return self.with_retry("GET", f"/emails/{email_id}", email_id=email_id).json()

    def close(self) -> None:
        self.client.close()
