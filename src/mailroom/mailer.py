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


class SendRefused(Exception):
    """A guard stopped the send before any request was made."""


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

    def send(self, to: str, subject: str, text: str) -> SendResult:
        check_recipient(to)
        response = self.client.post(
            "/emails", json={"from": FROM_ADDRESS, "to": to, "subject": subject, "text": text}
        )
        response.raise_for_status()
        return SendResult(response.status_code, response.json()["id"])

    def fetch(self, email_id: str) -> dict[str, Any]:
        response = self.client.get(f"/emails/{email_id}")
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self.client.close()
