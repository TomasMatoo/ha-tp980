"""Connectivity of the TP980 booster and probes."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import TP980ConfigEntry, TP980Coordinator
from .entity import TP980Entity, TP980ProbeEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TP980ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the booster and all known probes."""
    coordinator = entry.runtime_data

    @callback
    def _add_probe(index: int) -> None:
        async_add_entities([ProbeConnected(coordinator, index)])

    async_add_entities([BoosterConnected(coordinator)])
    for index in coordinator.known_probes:
        _add_probe(index)
    entry.async_on_unload(coordinator.async_add_probe_listener(_add_probe))


class BoosterConnected(TP980Entity, BinarySensorEntity):
    """On while Home Assistant is connected to the booster."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: TP980Coordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "connected")

    @property
    def is_on(self) -> bool:
        """Return the connection state."""
        return self.coordinator.connected


class ProbeConnected(TP980ProbeEntity, BinarySensorEntity):
    """On while the probe is sending data."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: TP980Coordinator, index: int) -> None:
        """Initialize."""
        super().__init__(coordinator, index, "connected")

    @property
    def is_on(self) -> bool:
        """Return if the probe is sending data."""
        return self._index in self.coordinator.probes
