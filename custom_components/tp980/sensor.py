"""Sensors of the TP980."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import TP980ConfigEntry, TP980Coordinator
from .protocol import ProbeReading

PARALLEL_UPDATES = 0

PROBE_COLORS = ("black", "white", "yellow", "red")


@dataclass(frozen=True, kw_only=True)
class ProbeSensorDescription(SensorEntityDescription):
    """Description of a probe sensor."""

    value_fn: Callable[[ProbeReading], float | int]


def _temperature(key: str, value_fn: Callable[[ProbeReading], float]) -> ProbeSensorDescription:
    return ProbeSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=value_fn,
    )


PROBE_SENSORS = (
    _temperature("core", lambda reading: reading.core),
    _temperature("ambient", lambda reading: reading.ambient),
    _temperature("tip", lambda reading: reading.tip),
    _temperature("middle", lambda reading: reading.middle),
    _temperature("rear", lambda reading: reading.rear),
    ProbeSensorDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda reading: reading.battery,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TP980ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the booster battery and all known probes."""
    coordinator = entry.runtime_data

    @callback
    def _add_probe(index: int) -> None:
        async_add_entities(
            ProbeSensor(coordinator, index, description) for description in PROBE_SENSORS
        )

    async_add_entities([BoosterBatterySensor(coordinator)])
    for index in coordinator.known_probes:
        _add_probe(index)
    entry.async_on_unload(coordinator.async_add_probe_listener(_add_probe))


class TP980Entity(SensorEntity):
    """Base entity."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator: TP980Coordinator) -> None:
        """Initialize."""
        self.coordinator = coordinator

    async def async_added_to_hass(self) -> None:
        """Subscribe to updates."""
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))


class BoosterBatterySensor(TP980Entity):
    """Battery of the booster (the display knows only 0 to 3 bars)."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: TP980Coordinator) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_battery"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, coordinator.address)})

    @property
    def available(self) -> bool:
        """Return if the booster is connected and has answered."""
        return self.coordinator.connected and self.coordinator.booster_battery is not None

    @property
    def native_value(self) -> int | None:
        """Return the battery level."""
        return self.coordinator.booster_battery


class ProbeSensor(TP980Entity):
    """One value of one probe."""

    entity_description: ProbeSensorDescription

    def __init__(
        self,
        coordinator: TP980Coordinator,
        index: int,
        description: ProbeSensorDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self.entity_description = description
        self._index = index
        probe_id = f"{coordinator.address}_probe{index + 1}"
        self._attr_unique_id = f"{probe_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, probe_id)},
            name=f"TP980 probe {index + 1} {PROBE_COLORS[index]}",
            manufacturer="ThermoPro",
            model="TempSpike Pro probe",
            via_device_id=coordinator.booster_device_id,
        )

    @property
    def available(self) -> bool:
        """Return if the probe is sending data."""
        return self._index in self.coordinator.probes

    @property
    def native_value(self) -> float | int | None:
        """Return the value."""
        if (reading := self.coordinator.probes.get(self._index)) is None:
            return None
        return self.entity_description.value_fn(reading)
