"""Sending a whole plan with asyncio: one by one, or several at once.

`latency` adds a pause before each request, to stand in for a slow
network (the practice server answers instantly). A semaphore keeps at
most `at_once` requests in flight, and asyncio.gather returns the results
in plan order, whatever order they finish in.
"""

import asyncio
import time
from dataclasses import asdict, dataclass

import httpx

from mailroom.mailer import (
    FROM_ADDRESS,
    START_SERVER,
    SendFailed,
    ServerDown,
    Settings,
    check_api_url,
    check_recipient,
    raise_for_problem,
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
) -> BatchReport:
    """Send every planned email. Guards run on the whole batch before anything is sent.

    The clock starts once the HTTP client exists: on some machines creating
    it takes a second (certificate loading), which is setup, not sending.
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

        async def send_one(entry: PlannedEmail) -> Outcome:
            async with limit:
                if latency:
                    await asyncio.sleep(latency)
                try:
                    response = await client.post(
                        "/emails",
                        json={"from": FROM_ADDRESS, "to": entry["to"], "subject": entry["subject"], "text": entry["text"]},
                    )
                except httpx.ConnectError:
                    raise ServerDown(
                        f"The practice mail server is not running at {settings.api_url}. "
                        f"Start it in another terminal with: {START_SERVER}"
                    ) from None
                try:
                    raise_for_problem(response)
                except SendFailed as error:
                    return Outcome(entry["to"], "failed", error=str(error))
                return Outcome(entry["to"], "sent", id=response.json()["id"])

        start = time.perf_counter()
        outcomes = list(await asyncio.gather(*(send_one(entry) for entry in plan)))
        return BatchReport(outcomes, time.perf_counter() - start)
