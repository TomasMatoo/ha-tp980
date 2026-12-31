"""ThermoPro TP980 (TempSpike Pro) integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN
from .coordinator import TP980ConfigEntry, TP980Coordinator

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: TP980ConfigEntry) -> bool:
    """Set up a booster."""
    coordinator = TP980Coordinator(hass, entry, entry.data[CONF_ADDRESS])
    booster = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, coordinator.address)},
        connections={(dr.CONNECTION_BLUETOOTH, coordinator.address)},
        name="TP980",
        manufacturer="ThermoPro",
        model="TempSpike Pro",
        model_id="TP980",
    )
    coordinator.booster_device_id = booster.id
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    @callback
    def _expire(_now) -> None:
        coordinator.async_expire_probes()

    entry.async_on_unload(async_track_time_interval(hass, _expire, timedelta(seconds=10)))
    entry.async_create_background_task(
        hass, coordinator.async_run(), f"tp980 {coordinator.address}"
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TP980ConfigEntry) -> bool:
    """Unload a booster. The connection task is cancelled by the config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
