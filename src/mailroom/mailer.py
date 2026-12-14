"""Talking to the practice mail server (a Resend look-alike) over HTTP.

Two guards make it impossible to email real people from here:
the server must be on this machine, and every recipient must be at
@example.com or @resend.dev.
"""

import os
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx

FROM_ADDRESS = "onboarding@resend.dev"
DEFAULT_API_URL = "http://localhost:4000"
DEFAULT_API_KEY = "re_practice"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
ALLOWED_DOMAINS = ("example.com", "resend.dev")


START_SERVER = "npx emulate@0.12.3 start --service resend"


class SendRefused(Exception):
    """A guard stopped the send before any request was made."""


class SendFailed(Exception):
    """The request was made but did not succeed. The message is one plain sentence."""


class Rejected(SendFailed):
    """The server said no (4xx). Sending the same thing again would fail the same way: never retry."""


class EmailNotFound(SendFailed):
    """GET /emails/{id} returned 404."""


class ServerDown(SendFailed):
    """No connection to the practice server."""


class ServerTrouble(SendFailed):
    """The server failed (5xx) or was too slow."""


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
    if status == 404 and email_id is not None:
        raise EmailNotFound(f"The email id {email_id} is unknown to the practice server ({message}).")
    if status == 401 or status == 403:
        # The practice server ignores the key; the real service answers 401.
        raise Rejected(f"The server refused the API key ({status}: {message}). Check RESEND_API_KEY.")
    if 400 <= status < 500:
        raise Rejected(f"The server rejected the email ({status}): {message}")
    raise ServerTrouble(f"The server had a problem ({status}): {message}")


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


class Mailer:
    """A small hand-written client for POST /emails and GET /emails/{id}."""

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        check_api_url(settings.api_url)
        self.settings = settings
        self.client = httpx.Client(
            base_url=settings.api_url,
            headers={"Authorization": f"Bearer {settings.api_key}"},
            timeout=10.0,
            transport=transport,
        )

    def request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            return self.client.request(method, path, **kwargs)
        except httpx.ConnectError:
            raise ServerDown(
                f"The practice mail server is not running at {self.settings.api_url}. "
                f"Start it in another terminal with: {START_SERVER}"
            ) from None
        except httpx.TimeoutException:
            raise ServerTrouble(f"The practice mail server at {self.settings.api_url} did not answer in time.") from None

    def send(self, to: str, subject: str, text: str) -> SendResult:
        check_recipient(to)
        response = self.request(
            "POST", "/emails", json={"from": FROM_ADDRESS, "to": to, "subject": subject, "text": text}
        )
        raise_for_problem(response)
        return SendResult(response.status_code, response.json()["id"])

    def fetch(self, email_id: str) -> dict[str, Any]:
        response = self.request("GET", f"/emails/{email_id}")
        raise_for_problem(response, email_id=email_id)
        return response.json()

    def close(self) -> None:
        self.client.close()
