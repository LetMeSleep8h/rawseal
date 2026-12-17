"""Tests for strict, integer-exact UTC time parsing and formatting."""

from __future__ import annotations

import pytest

from rawseal.timeutil import day_start_ms, day_str, hour_str, iso, parse_time_ms


@pytest.mark.parametrize(
    "value",
    ["1_000", "+5", "٥", "５", "1 000", "1.5", "--5", "-", ""],
)
def test_parse_time_ms_rejects_non_ascii_digit_forms(value: str) -> None:
    """Only ASCII digits (with an optional leading minus) form an integer timestamp."""
    with pytest.raises(ValueError):
        parse_time_ms(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [("0", 0), ("5", 5), ("-5", -5), (" 1700000000123 ", 1700000000123)],
)
def test_parse_time_ms_accepts_plain_integer_milliseconds(value: str, expected: int) -> None:
    """Plain integer millisecond timestamps keep parsing as before."""
    assert parse_time_ms(value) == expected


def test_parse_time_ms_iso_round_trip_is_exact() -> None:
    """ISO timestamps round-trip through integer milliseconds without float drift."""
    for t_ms in [0, -1, 1700000000123, 253402300799999]:
        assert parse_time_ms(iso(t_ms)) == t_ms


def test_parse_time_ms_iso_keeps_millisecond_precision_far_future() -> None:
    """A far-future ISO timestamp keeps its exact millisecond value."""
    assert parse_time_ms("9999-12-31T23:59:59.999Z") == 253402300799999


def test_day_and_hour_str_are_exact_at_day_boundaries() -> None:
    """Day and hour formatting use integer arithmetic at exact boundaries."""
    start = day_start_ms("2026-12-16")
    assert day_str(start) == "2026-12-16"
    assert hour_str(start) == "00"
    assert day_str(start - 1) == "2026-12-15"
    assert hour_str(start - 1) == "23"
    assert parse_time_ms("2026-12-16") == start

@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1970-01-01T00:00:00.001500Z", 2),
        ("1969-12-31T23:59:59.998500Z", -2),
    ],
)
def test_parse_time_ms_half_millisecond_ties_round_to_even(value: str, expected: int) -> None:
    """Half-millisecond ties round to the even millisecond on both sides of the epoch."""
    assert parse_time_ms(value) == expected
