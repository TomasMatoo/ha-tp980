"""Persistent BLE connection to the TP980 booster."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable

from bleak import BleakClient
from bleak.exc import BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    close_stale_connections_by_address,
    establish_connection,
)
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback

from .const import (
    ADVERTISEMENT_MAX_AGE,
    ADVERTISEMENT_POLL,
    BATTERY_INTERVAL,
    CHAR_NOTIFY,
    CHAR_WRITE,
    CONF_PROBES,
    PROBE_TIMEOUT,
)
from .protocol import (
    CMD_BOOSTER_BATTERY,
    BoosterBattery,
    ProbeReading,
    parse_frame,
)

_LOGGER = logging.getLogger(__name__)

type TP980ConfigEntry = ConfigEntry[TP980Coordinator]


class TP980Coordinator:
    """Keep the connection open and hold the latest readings."""

    def __init__(self, hass: HomeAssistant, entry: TP980ConfigEntry, address: str) -> None:
        """Initialize."""
        self.hass = hass
        self.entry = entry
        self.address = address
        self.connected = False
        self.booster_device_id = ""
        self.booster_battery: int | None = None
        self.probes: dict[int, ProbeReading] = {}
        self._last_seen: dict[int, float] = {}
        self._listeners: set[Callable[[], None]] = set()
        self._probe_listeners: set[Callable[[int], None]] = set()
        self._disconnected = asyncio.Event()
        self._last_advertisement = 0.0

    @property
    def known_probes(self) -> list[int]:
        """Probes seen at any time in the past."""
        return list(self.entry.data.get(CONF_PROBES, []))

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call listener on every data change."""
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    @callback
    def async_add_probe_listener(self, listener: Callable[[int], None]) -> Callable[[], None]:
        """Call listener when a probe is seen for the first time."""
        self._probe_listeners.add(listener)
        return lambda: self._probe_listeners.discard(listener)

    @callback
    def _async_update_listeners(self) -> None:
        for listener in list(self._listeners):
            listener()

    @callback
    def async_expire_probes(self) -> None:
        """Drop readings of probes which stopped sending."""
        limit = time.monotonic() - PROBE_TIMEOUT
        expired = [index for index, seen in self._last_seen.items() if seen < limit]
        for index in expired:
            del self._last_seen[index]
            self.probes.pop(index, None)
        if expired:
            self._async_update_listeners()

    @callback
    def async_handle_frame(self, data: bytes | bytearray) -> None:
        """Process one notification."""
        frame = parse_frame(data)
        if isinstance(frame, BoosterBattery):
            if frame.percent != self.booster_battery:
                self.booster_battery = frame.percent
                self._async_update_listeners()
            return
        if not isinstance(frame, ProbeReading):
            _LOGGER.debug("%s: unknown frame %s", self.address, bytes(data).hex(" "))
            return
        self._last_seen[frame.index] = time.monotonic()
        if frame.index not in self.known_probes:
            self.hass.config_entries.async_update_entry(
                self.entry,
                data={
                    **self.entry.data,
                    CONF_PROBES: sorted([*self.known_probes, frame.index]),
                },
            )
            for listener in list(self._probe_listeners):
                listener(frame.index)
        if self.probes.get(frame.index) != frame:
            self.probes[frame.index] = frame
            self._async_update_listeners()

    @callback
    def _async_on_disconnect(self, _client: BleakClient) -> None:
        self._disconnected.set()

    @callback
    def _async_reset(self) -> None:
        self.connected = False
        self.booster_battery = None
        self.probes.clear()
        self._last_seen.clear()
        self._async_update_listeners()

    @callback
    def _async_is_advertising(self) -> bool:
        """Return if there is a fresh advertisement which was not used yet."""
        info = bluetooth.async_last_service_info(self.hass, self.address, connectable=True)
        if info is None or info.time <= self._last_advertisement:
            return False
        if time.monotonic() - info.time > ADVERTISEMENT_MAX_AGE:
            return False
        self._last_advertisement = info.time
        return True

    async def async_run(self) -> None:
        """Connect whenever the booster advertises, until cancelled."""
        await close_stale_connections_by_address(self.address)
        while True:
            if self._async_is_advertising():
                try:
                    await self._async_session()
                except (BleakError, TimeoutError) as err:
                    _LOGGER.debug("%s: connection failed: %s", self.address, err)
                except Exception:
                    _LOGGER.exception("%s: unexpected error", self.address)
            await asyncio.sleep(ADVERTISEMENT_POLL)

    async def _async_session(self) -> None:
        """Run one connection."""
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if device is None:
            return
        self._disconnected.clear()
        client = await establish_connection(
            BleakClientWithServiceCache,
            device,
            self.entry.title,
            disconnected_callback=self._async_on_disconnect,
        )
        try:
            await client.start_notify(
                CHAR_NOTIFY, lambda _char, data: self.async_handle_frame(data)
            )
            self.connected = True
            _LOGGER.debug("%s: connected", self.address)
            self._async_update_listeners()
            while not self._disconnected.is_set():
                await client.write_gatt_char(CHAR_WRITE, CMD_BOOSTER_BATTERY, response=True)
                try:
                    async with asyncio.timeout(BATTERY_INTERVAL):
                        await self._disconnected.wait()
                except TimeoutError:
                    continue
        finally:
            self._async_reset()
            await client.disconnect()
