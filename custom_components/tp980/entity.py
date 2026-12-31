"""Base entities of the TP980."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .coordinator import TP980Coordinator

PROBE_COLORS = ("black", "white", "yellow", "red")


class TP980Entity(Entity):
    """Entity of the booster."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator: TP980Coordinator, key: str) -> None:
        """Initialize."""
        self.coordinator = coordinator
        self._attr_unique_id = f"{coordinator.address}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, coordinator.address)})

    async def async_added_to_hass(self) -> None:
        """Subscribe to updates."""
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))


class TP980ProbeEntity(TP980Entity):
    """Entity of one probe."""

    def __init__(self, coordinator: TP980Coordinator, index: int, key: str) -> None:
        """Initialize."""
        super().__init__(coordinator, f"probe{index + 1}_{key}")
        self._index = index
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{coordinator.address}_probe{index + 1}")},
            name=f"TP980 probe {index + 1} {PROBE_COLORS[index]}",
            manufacturer="ThermoPro",
            model="TempSpike Pro probe",
            via_device_id=coordinator.booster_device_id,
        )
