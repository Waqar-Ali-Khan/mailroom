"""Step 17: send the whole plan, one by one or several at once."""

import asyncio
import json
import time

import httpx
import pytest

from mailroom.batch import Outcome, send_all
from mailroom.issue import load_issue
from mailroom.mailer import SendRefused, Settings
from mailroom.plan import PlannedEmail, build_plan
from mailroom.subscribers import load_subscribers

PRACTICE = Settings("http://localhost:4000", "re_practice")


class FakeServer:
    """Counts how many requests are in flight at once, and records every recipient."""

    def __init__(self, delay: float = 0.01) -> None:
        self.delay = delay
        self.in_flight = 0
        self.max_in_flight = 0
        self.received: list[str] = []

    async def handle(self, request: httpx.Request) -> httpx.Response:
        self.in_flight += 1
        self.max_in_flight = max(self.max_in_flight, self.in_flight)
        try:
            await asyncio.sleep(self.delay)
            to = json.loads(request.content)["to"]
            self.received.append(to)
            return httpx.Response(200, json={"id": f"id-{to}"})
        finally:
            self.in_flight -= 1

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handle)


@pytest.fixture
def plan() -> list[PlannedEmail]:
    return build_plan(load_issue("issues/issue-01.md"), load_subscribers())


def run(plan: list[PlannedEmail], server: FakeServer, latency: float, at_once: int) -> list[Outcome]:
    report = asyncio.run(send_all(plan, PRACTICE, latency=latency, at_once=at_once, transport=server.transport()))
    return report.outcomes


def test_one_email_per_subscriber(plan: list[PlannedEmail]) -> None:
    server = FakeServer()
    outcomes = run(plan, server, latency=0, at_once=5)
    assert len(outcomes) == 24
    assert sorted(server.received) == sorted(e["to"] for e in plan)
    assert all(o.status == "sent" for o in outcomes)


def test_results_keep_plan_order(plan: list[PlannedEmail]) -> None:
    outcomes = run(plan, FakeServer(), latency=0, at_once=5)
    assert [o.to for o in outcomes] == [e["to"] for e in plan]
    assert outcomes[0].to == "ayesha.khan@example.com"
    assert outcomes[0].id == "id-ayesha.khan@example.com"


def test_never_more_than_five_at_once(plan: list[PlannedEmail]) -> None:
    server = FakeServer()
    run(plan, server, latency=0.01, at_once=5)
    assert server.max_in_flight == 5


def test_one_by_one_means_one_at_a_time(plan: list[PlannedEmail]) -> None:
    server = FakeServer()
    run(plan, server, latency=0, at_once=1)
    assert server.max_in_flight == 1


def test_five_at_once_is_much_faster(plan: list[PlannedEmail]) -> None:
    start = time.perf_counter()
    run(plan, FakeServer(delay=0), latency=0.02, at_once=1)
    one_by_one = time.perf_counter() - start

    start = time.perf_counter()
    run(plan, FakeServer(delay=0), latency=0.02, at_once=5)
    five = time.perf_counter() - start

    assert one_by_one >= 24 * 0.02
    assert five < one_by_one / 2


def test_a_bad_recipient_stops_the_batch_before_any_send(plan: list[PlannedEmail]) -> None:
    server = FakeServer()
    bad = [*plan, {"to": "sara.ali@gmail.com", "subject": "x", "text": "y"}]
    with pytest.raises(SendRefused):
        run(bad, server, latency=0, at_once=5)
    assert server.received == []


def test_a_failed_email_is_reported_not_lost(plan: list[PlannedEmail]) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        if json.loads(request.content)["to"] == "tom.becker@example.com":
            return httpx.Response(422, json={"message": "Invalid to"})
        return httpx.Response(200, json={"id": "ok"})

    outcomes = asyncio.run(send_all(plan, PRACTICE, latency=0, at_once=5, transport=httpx.MockTransport(handle))).outcomes
    failed = [o for o in outcomes if o.status == "failed"]
    assert [o.to for o in failed] == ["tom.becker@example.com"]
    assert "Invalid to" in (failed[0].error or "")
    assert len(outcomes) == 24
