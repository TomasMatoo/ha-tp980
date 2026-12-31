"""BLE protocol of the ThermoPro TP980 booster (no Home Assistant imports)."""

from __future__ import annotations

import struct
from dataclasses import dataclass

CMD_BOOSTER_BATTERY = b"\x06"

FRAME_PROBE = 0x20
FRAME_BOOSTER_BATTERY = 0x06
PROBE_FRAME_LENGTH = 18
MAX_PROBES = 4
BOOSTER_BATTERY_BARS = 3

# Measured: a probe shut down at about 1820 mV, 2100 mV was about one hour earlier.
# 2750 mV for a full probe is an estimate.
MV_EMPTY = 1820
MV_LOW = 2100
MV_FULL = 2750


@dataclass(frozen=True, slots=True)
class ProbeReading:
    """One reading of one probe. Temperatures are in degrees Celsius."""

    index: int
    tip: float
    middle: float
    rear: float
    ambient: float
    battery_mv: int

    @property
    def core(self) -> float:
        """Lowest internal temperature, the value the app calls Internal."""
        return min(self.tip, self.middle, self.rear)

    @property
    def battery(self) -> int:
        """Approximate battery level in percent."""
        return battery_percent(self.battery_mv)


@dataclass(frozen=True, slots=True)
class BoosterBattery:
    """Battery of the booster as shown on its display."""

    bars: int

    @property
    def percent(self) -> int:
        """Battery bars converted to percent."""
        bars = max(0, min(BOOSTER_BATTERY_BARS, self.bars))
        return round(bars * 100 / BOOSTER_BATTERY_BARS)


def battery_percent(millivolts: int) -> int:
    """Convert the probe battery voltage to percent."""
    if millivolts < MV_LOW:
        value = (millivolts - MV_EMPTY) * 10 / (MV_LOW - MV_EMPTY)
    else:
        value = 10 + (millivolts - MV_LOW) * 90 / (MV_FULL - MV_LOW)
    return round(max(0.0, min(100.0, value)))


def _celsius(raw: float) -> float:
    return round((raw - 86) / 1.8, 1)


def parse_frame(data: bytes | bytearray) -> ProbeReading | BoosterBattery | None:
    """Parse a notification. Unknown frames return None."""
    if not data:
        return None
    if data[0] == FRAME_BOOSTER_BATTERY and len(data) >= 2:
        return BoosterBattery(bars=data[1])
    if data[0] != FRAME_PROBE or len(data) < PROBE_FRAME_LENGTH:
        return None
    index, ambient, millivolts, tip, middle, rear = struct.unpack_from("<BHHfff", data, 1)
    if index >= MAX_PROBES:
        return None
    return ProbeReading(
        index=index,
        tip=_celsius(tip),
        middle=_celsius(middle),
        rear=_celsius(rear),
        ambient=_celsius(ambient),
        battery_mv=millivolts,
    )
