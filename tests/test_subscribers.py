from datetime import date

import pytest

from mailroom.dates import next_send_date
from mailroom.subscribers import Subscriber, count_by_group, count_joined_since, count_with_consent, load_subscribers

RUN_DATE = date(2026, 11, 20)


def joined(day: date) -> list[Subscriber]:
    s = Subscriber(
        first_name="A", last_name="B", email="a.b@example.com", group="tea-curious", joined_on=day, consent="waitlist form"
    )
    return [s]


@pytest.fixture
def rows():
    return load_subscribers("data/subscribers.csv")


def test_there_are_24_subscribers(rows):
    assert len(rows) == 24


def test_each_group_has_8(rows):
    assert count_by_group(rows) == {
        "daily-drinkers": 8,
        "gift-buyers": 8,
        "tea-curious": 8,
    }


def test_everyone_has_consent(rows):
    assert count_with_consent(rows) == 24


def test_seven_joined_in_the_last_30_days(rows):
    assert count_joined_since(rows, RUN_DATE, 30) == 7


def test_exactly_30_days_ago_counts():
    assert count_joined_since(joined(date(2026, 10, 21)), RUN_DATE, 30) == 1


def test_31_days_ago_does_not_count():
    assert count_joined_since(joined(date(2026, 10, 20)), RUN_DATE, 30) == 0


def test_next_send_is_first_monday_of_next_month():
    assert next_send_date(RUN_DATE) == date(2026, 12, 7)


def test_send_after_that_crosses_the_year():
    assert next_send_date(date(2026, 12, 7)) == date(2027, 1, 4)
