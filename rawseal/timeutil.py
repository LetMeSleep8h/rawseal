"""UTC time helpers for rawseal.

All timestamps are integer UTC milliseconds since the Unix epoch.
"""

from __future__ import annotations

import datetime as dt
import re
import time

MS = 1000
MINUTE_MS = 60 * MS
HOUR_MS = 60 * MINUTE_MS
DAY_MS = 24 * HOUR_MS

DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$", re.ASCII)
EPOCH_MS_RE = re.compile(r"^-?[0-9]+$", re.ASCII)
EPOCH = dt.datetime(1970, 1, 1, tzinfo=dt.UTC)


def is_valid_day(day: str) -> bool:
    """Return ``True`` if ``day`` is a strict calendar ``YYYY-MM-DD`` UTC date."""
    if not isinstance(day, str) or not DAY_RE.fullmatch(day):
        return False
    try:
        dt.date(int(day[0:4]), int(day[5:7]), int(day[8:10]))
    except ValueError:
        return False
    return True


def validate_day(day: str) -> str:
    """Validate that ``day`` is a strict calendar ``YYYY-MM-DD`` UTC date and return it."""
    if not is_valid_day(day):
        raise ValueError(f"invalid UTC day {day!r}: expected YYYY-MM-DD")
    return day


class Clock:
    """UTC wall clock and monotonic clock interface."""

    def now_ms(self) -> int:
        """Return the current UTC wall-clock time in integer milliseconds."""
        return time.time_ns() // 1_000_000

    def monotonic(self) -> float:
        """Return a monotonic timer value in seconds."""
        return time.monotonic()


class FakeClock(Clock):
    """Deterministic controllable clock for tests and synthetic replays."""

    def __init__(self, start_ms: int) -> None:
        """Initialize the clock at ``start_ms`` UTC epoch milliseconds."""
        self.t = int(start_ms)
        self.mono = 0.0

    def now_ms(self) -> int:
        """Return the current fake UTC time in integer milliseconds."""
        return self.t

    def monotonic(self) -> float:
        """Return the elapsed fake monotonic time in seconds."""
        return self.mono

    def advance(self, ms: int) -> None:
        """Advance both wall time and monotonic time by ``ms`` milliseconds."""
        self.t += ms
        self.mono += ms / 1000.0


def _datetime_from_ms(t_ms: int) -> dt.datetime:
    """Return the UTC datetime for integer epoch milliseconds, without floats."""
    return EPOCH + dt.timedelta(milliseconds=t_ms)


def day_str(t_ms: int) -> str:
    """Format UTC epoch milliseconds as ``YYYY-MM-DD``."""
    return _datetime_from_ms(t_ms).strftime("%Y-%m-%d")


def hour_str(t_ms: int) -> str:
    """Format UTC epoch milliseconds as a two-digit UTC hour ``00``..``23``."""
    return _datetime_from_ms(t_ms).strftime("%H")


def day_start_ms(day: str) -> int:
    """Return UTC epoch milliseconds for ``YYYY-MM-DD 00:00:00.000Z``."""
    validate_day(day)
    parsed = dt.datetime(int(day[0:4]), int(day[5:7]), int(day[8:10]), tzinfo=dt.UTC)
    return (parsed - EPOCH).days * DAY_MS


def iso(t_ms: int | None) -> str:
    """Format UTC epoch milliseconds as an ISO-8601 UTC string, or ``-`` if ``None``."""
    if t_ms is None:
        return "-"
    stamp = _datetime_from_ms(t_ms)
    return stamp.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def parse_time_ms(value: str) -> int:
    """Parse an integer millisecond timestamp, ``YYYY-MM-DD`` date, or ISO-8601 UTC timestamp.

    The integer form accepts ASCII digits only, with an optional leading
    minus, so spellings such as ``1_000``, ``+5`` and non-ASCII digits are
    rejected instead of being silently accepted by :func:`int`.
    """
    text = value.strip()
    if not text:
        raise ValueError("empty timestamp")
    if EPOCH_MS_RE.fullmatch(text):
        return int(text)
    if len(text) == 10 and text[4] == "-" and text[7] == "-":
        return day_start_ms(text)
    if text.endswith("Z") or text.endswith("z"):
        text = text[:-1] + "+00:00"
    parsed = dt.datetime.fromisoformat(text)
    parsed = parsed.replace(tzinfo=dt.UTC) if parsed.tzinfo is None else parsed.astimezone(dt.UTC)
    delta = parsed - EPOCH
    total_us = (delta.days * 86_400 + delta.seconds) * 1_000_000 + delta.microseconds
    # Round to the nearest millisecond with integer arithmetic only, so
    # far-future timestamps keep exact millisecond precision.
    quotient, remainder = divmod(total_us, 1000)
    if remainder > 500 or (remainder == 500 and quotient % 2 == 1):
        quotient += 1
    return quotient


def days_between(first: str, last: str) -> list[str]:
    """Return an inclusive sorted list of UTC ``YYYY-MM-DD`` strings from ``first`` to ``last``."""
    validate_day(first)
    validate_day(last)
    cur = dt.datetime(int(first[0:4]), int(first[5:7]), int(first[8:10]), tzinfo=dt.UTC)
    end = dt.datetime(int(last[0:4]), int(last[5:7]), int(last[8:10]), tzinfo=dt.UTC)
    out: list[str] = []
    while cur <= end:
        out.append(cur.strftime("%Y-%m-%d"))
        cur += dt.timedelta(days=1)
    return out


def prev_day(day: str) -> str:
    """Return the UTC calendar date immediately before ``day``."""
    validate_day(day)
    parsed = dt.datetime(int(day[0:4]), int(day[5:7]), int(day[8:10]), tzinfo=dt.UTC)
    return (parsed - dt.timedelta(days=1)).strftime("%Y-%m-%d")


def next_day(day: str) -> str:
    """Return the UTC calendar date immediately after ``day``."""
    validate_day(day)
    parsed = dt.datetime(int(day[0:4]), int(day[5:7]), int(day[8:10]), tzinfo=dt.UTC)
    return (parsed + dt.timedelta(days=1)).strftime("%Y-%m-%d")
