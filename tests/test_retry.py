"""Step 18: retry only what is worth retrying, with an idempotency key on every send."""

import asyncio
import json

import httpx
import pytest

from mailroom.batch import send_all
from mailroom.plan import PlannedEmail
from mailroom.mailer import (
    Mailer,
    RateLimited,
    Rejected,
    ServerDown,
    ServerTrouble,
    Settings,
    idempotency_key,
)

PRACTICE = Settings("http://localhost:4000", "re_practice")


class Script:
    """A fake server that answers from a script, one item per request."""

    def __init__(self, *answers: int | type[Exception]) -> None:
        self.answers = list(answers)
        self.requests: list[httpx.Request] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, type):
            raise answer("scripted failure")
        if answer == 200:
            return httpx.Response(200, json={"id": "email-1"})
        return httpx.Response(answer, json={"statusCode": answer, "message": f"scripted {answer}"})


def mailer_for(script: Script, waits: list[float]) -> Mailer:
    return Mailer(PRACTICE, transport=httpx.MockTransport(script.handle), sleep=waits.append)


def send(m: Mailer) -> str:
    return m.send("delivered@resend.dev", "Hi", "text", idempotency_key="issue-01/delivered@resend.dev").id


@pytest.mark.parametrize("status", [500, 502, 503, 429])
def test_5xx_and_429_are_retried(status: int) -> None:
    script, waits = Script(status, 200), []
    assert send(mailer_for(script, waits)) == "email-1"
    assert len(script.requests) == 2
    assert waits == [0.5]


def test_no_connection_is_retried() -> None:
    script, waits = Script(httpx.ConnectError, 200), []
    assert send(mailer_for(script, waits)) == "email-1"
    assert len(script.requests) == 2


def test_timeout_is_retried() -> None:
    script, waits = Script(httpx.ReadTimeout, 200), []
    assert send(mailer_for(script, waits)) == "email-1"
    assert len(script.requests) == 2


def test_at_most_three_tries_with_growing_waits() -> None:
    script, waits = Script(503), []
    with pytest.raises(ServerTrouble):
        send(mailer_for(script, waits))
    assert len(script.requests) == 3
    assert waits == [0.5, 1.0]


def test_three_failed_connections_end_as_server_down() -> None:
    script, waits = Script(httpx.ConnectError), []
    with pytest.raises(ServerDown):
        send(mailer_for(script, waits))
    assert len(script.requests) == 3


def test_429_three_times_ends_as_rate_limited() -> None:
    with pytest.raises(RateLimited):
        send(mailer_for(Script(429), []))


@pytest.mark.parametrize("status", [400, 401, 403, 404, 409, 422])
def test_4xx_is_never_retried(status: int) -> None:
    script, waits = Script(status), []
    with pytest.raises(Rejected):
        send(mailer_for(script, waits))
    assert len(script.requests) == 1
    assert waits == []


def test_every_try_carries_the_same_idempotency_key() -> None:
    script = Script(503, 503, 200)
    send(mailer_for(script, []))
    keys = {r.headers["Idempotency-Key"] for r in script.requests}
    assert keys == {"issue-01/delivered@resend.dev"}


def test_key_is_built_from_issue_and_recipient() -> None:
    assert idempotency_key("issues/issue-01.md", "ayesha.khan@example.com") == "issue-01/ayesha.khan@example.com"
    assert idempotency_key("issues/issue-01.md", "a@example.com") != idempotency_key("issues/issue-02.md", "a@example.com")
    assert idempotency_key("issues/issue-01.md", "a@example.com") != idempotency_key("issues/issue-01.md", "b@example.com")


class IdempotentServer:
    """Behaves like the practice server: same key + same body -> same id; same key + new body -> 409."""

    def __init__(self) -> None:
        self.seen: dict[str, tuple[bytes, str]] = {}
        self.stored: list[str] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        key = request.headers.get("Idempotency-Key", "")
        if key in self.seen:
            body, email_id = self.seen[key]
            if body == request.content:
                return httpx.Response(200, json={"id": email_id})
            return httpx.Response(409, json={"statusCode": 409, "name": "invalid_idempotent_request",
                                             "message": "The idempotency key was used with a different request"})
        email_id = f"email-{len(self.stored) + 1}"
        self.seen[key] = (request.content, email_id)
        self.stored.append(email_id)
        return httpx.Response(200, json={"id": email_id})


def test_same_key_twice_gives_one_email_and_a_new_subject_gives_409() -> None:
    server = IdempotentServer()
    m = Mailer(PRACTICE, transport=httpx.MockTransport(server.handle), sleep=lambda _: None)
    key = idempotency_key("issues/issue-01.md", "delivered@resend.dev")
    first = m.send("delivered@resend.dev", "Hello", "text", idempotency_key=key)
    second = m.send("delivered@resend.dev", "Hello", "text", idempotency_key=key)
    assert first.id == second.id
    assert len(server.stored) == 1
    with pytest.raises(Rejected) as info:
        m.send("delivered@resend.dev", "A different subject", "text", idempotency_key=key)
    assert "409" in str(info.value)


def test_batch_retries_and_sends_keys() -> None:
    attempts: dict[str, int] = {}

    def handle(request: httpx.Request) -> httpx.Response:
        to = json.loads(request.content)["to"]
        attempts[to] = attempts.get(to, 0) + 1
        if attempts[to] == 1 and to == "ayesha.khan@example.com":
            return httpx.Response(503, json={"message": "busy"})
        return httpx.Response(200, json={"id": request.headers["Idempotency-Key"]})

    plan: list[PlannedEmail] = [{"to": "ayesha.khan@example.com", "subject": "s", "text": "t"}]
    report = asyncio.run(
        send_all(plan, PRACTICE, transport=httpx.MockTransport(handle), issue_path="issues/issue-01.md", retry_wait=0)
    )
    assert report.outcomes[0].status == "sent"
    assert report.outcomes[0].id == "issue-01/ayesha.khan@example.com"
    assert attempts["ayesha.khan@example.com"] == 2
