"""Sending a whole plan with asyncio: one by one, or several at once.

`latency` adds a pause before each request, to stand in for a slow
network (the practice server answers instantly). A semaphore keeps at
most `at_once` requests in flight, and asyncio.gather returns the results
in plan order, whatever order they finish in. Each email uses the same
retry rule and idempotency key as Mailer.send.
"""

import asyncio
import time
from dataclasses import asdict, dataclass

import httpx

from mailroom.mailer import (
    FIRST_WAIT,
    MAX_TRIES,
    RETRYABLE,
    SendFailed,
    ServerDown,
    Settings,
    check_api_url,
    check_recipient,
    connection_problem,
    email_json,
    idempotency_key,
    raise_for_problem,
    wait_before_try,
)
from mailroom.plan import PlannedEmail


@dataclass
class Outcome:
    to: str
    status: str  # "sent" or "failed"
    id: str | None = None
    error: str | None = None

    def as_dict(self) -> dict[str, str | None]:
        return asdict(self)


@dataclass
class BatchReport:
    outcomes: list[Outcome]
    seconds: float  # time spent sending, after the client is set up


async def send_all(
    plan: list[PlannedEmail],
    settings: Settings,
    latency: float = 0.0,
    at_once: int = 1,
    transport: httpx.AsyncBaseTransport | None = None,
    issue_path: str | None = None,
    retry_wait: float = FIRST_WAIT,
) -> BatchReport:
    """Send every planned email. Guards run on the whole batch before anything is sent.

    The clock starts once the HTTP client exists: on some machines creating
    it takes a second (certificate loading), which is setup, not sending.
    If every try to every email finds no server, ServerDown is raised.
    """
    if at_once < 1:
        raise ValueError("at_once must be 1 or more")
    check_api_url(settings.api_url)
    for entry in plan:
        check_recipient(entry["to"])

    limit = asyncio.Semaphore(at_once)
    async with httpx.AsyncClient(
        base_url=settings.api_url,
        headers={"Authorization": f"Bearer {settings.api_key}"},
        timeout=10.0,
        transport=transport,
    ) as client:

        async def attempt(entry: PlannedEmail) -> str:
            headers = {"Idempotency-Key": idempotency_key(issue_path, entry["to"])} if issue_path else {}
            try:
                response = await client.post(
                    "/emails", json=email_json(entry["to"], entry["subject"], entry["text"]), headers=headers
                )
            except httpx.TransportError as error:
                raise connection_problem(error, settings.api_url) from None
            raise_for_problem(response)
            return response.json()["id"]

        async def send_one(entry: PlannedEmail) -> Outcome:
            async with limit:
                if latency:
                    await asyncio.sleep(latency)
                for try_number in range(1, MAX_TRIES + 1):
                    try:
                        return Outcome(entry["to"], "sent", id=await attempt(entry))
                    except RETRYABLE as error:
                        if try_number == MAX_TRIES:
                            return Outcome(entry["to"], "failed", error=str(error))
                        await asyncio.sleep(wait_before_try(try_number + 1, retry_wait))
                    except SendFailed as error:
                        return Outcome(entry["to"], "failed", error=str(error))
                raise AssertionError("unreachable")

        start = time.perf_counter()
        outcomes = list(await asyncio.gather(*(send_one(entry) for entry in plan)))
        seconds = time.perf_counter() - start

    down = [o for o in outcomes if o.error and "not running" in o.error]
    if outcomes and len(down) == len(outcomes):
        raise ServerDown(down[0].error or "")
    return BatchReport(outcomes, seconds)
