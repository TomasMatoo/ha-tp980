"""Frames captured from a real TP980 (firmware V1.1.7)."""

import pytest

from custom_components.tp980.protocol import (
    BoosterBattery,
    ProbeReading,
    battery_percent,
    parse_frame,
)


def frame(text: str) -> bytes:
    return bytes.fromhex(text.replace("-", ""))


def test_white_probe() -> None:
    reading = parse_frame(frame("20-01-2E-01-12-0A-33-F3-6A-43-33-F3-61-43-33-83-62-43"))
    assert isinstance(reading, ProbeReading)
    assert reading.index == 1
    assert reading.ambient == 120.0
    assert (reading.tip, reading.middle, reading.rear) == (82.7, 77.7, 78.1)
    assert reading.core == 77.7
    assert reading.battery_mv == 2578


def test_black_probe() -> None:
    reading = parse_frame(frame("20-00-53-01-DA-07-33-F3-58-43-66-66-62-43-33-D3-60-43"))
    assert isinstance(reading, ProbeReading)
    assert reading.index == 0
    assert reading.battery_mv == 2010
    assert reading.battery == 7


def test_booster_battery() -> None:
    assert parse_frame(frame("06-03-00")) == BoosterBattery(3)
    assert [BoosterBattery(bars).percent for bars in range(4)] == [0, 33, 67, 100]


@pytest.mark.parametrize("data", ["", "04", "1A-00-08", "20-01-2E", "54-01-00-00", "20-07" + "-00" * 16])
def test_ignored(data: str) -> None:
    assert parse_frame(frame(data)) is None


@pytest.mark.parametrize(("mv", "percent"), [(1500, 0), (1820, 0), (2100, 10), (2750, 100), (3000, 100)])
def test_battery_percent(mv: int, percent: int) -> None:
    assert battery_percent(mv) == percent
