"""Sending through the official `resend` package, for comparison with mailer.py.

The package reads RESEND_API_URL once, when it is imported, so we set
resend.api_url and resend.api_key explicitly from our Settings each time.
Our guards run first: the package itself would happily send anywhere.
"""

import resend
from resend.exceptions import ResendError

from mailroom.mailer import (
    FROM_ADDRESS,
    Rejected,
    SendFailed,
    SendResult,
    ServerDown,
    Settings,
    START_SERVER,
    check_api_url,
    check_recipient,
)


def send_with_sdk(settings: Settings, to: str, subject: str, text: str, idempotency_key: str | None = None) -> SendResult:
    check_api_url(settings.api_url)
    check_recipient(to)
    resend.api_url = settings.api_url
    resend.api_key = settings.api_key
    params: resend.Emails.SendParams = {"from": FROM_ADDRESS, "to": [to], "subject": subject, "text": text}
    options: resend.Emails.SendOptions = {"idempotency_key": idempotency_key} if idempotency_key else {}
    try:
        email = resend.Emails.send(params, options)
    except ResendError as error:
        # The package reports "no connection" as code 500, type HttpClientError.
        if error.error_type == "HttpClientError":
            raise ServerDown(
                f"The practice mail server is not running at {settings.api_url}. "
                f"Start it in another terminal with: {START_SERVER}"
            ) from None
        code = int(error.code) if str(error.code).isdigit() else 500
        if 400 <= code < 500:
            raise Rejected(f"The server rejected the email ({code}): {error.message}") from None
        raise SendFailed(f"The server had a problem ({code}): {error.message}") from None
    return SendResult(200, email["id"])
