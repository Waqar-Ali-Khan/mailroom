"""Date rules. Nothing here reads today's date: the caller passes it in."""

from datetime import date, timedelta


def parse_date(text: str) -> date:
    """Parse a YYYY-MM-DD date."""
    return date.fromisoformat(text)


def days_before(run_date: date, days: int) -> date:
    return run_date - timedelta(days=days)


def next_send_date(run_date: date) -> date:
    """The first Monday of the month after run_date."""
    if run_date.month == 12:
        first = date(run_date.year + 1, 1, 1)
    else:
        first = date(run_date.year, run_date.month + 1, 1)
    # Monday is weekday 0.
    return first + timedelta(days=(0 - first.weekday()) % 7)
