"""Setup, entities, disconnect and config flow with a mocked BLE client."""

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER
from homeassistant.const import CONF_ADDRESS
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr

from custom_components.tp980.coordinator import TP980Coordinator
from custom_components.tp980.const import CHAR_WRITE, CONF_PROBES, DOMAIN

ADDRESS = "08:B9:5F:00:00:01"
WHITE = bytes.fromhex("20012E01120A33F36A4333F36143338362 43".replace(" ", ""))
MOD = "custom_components.tp980.coordinator"


class FakeClient:
    def __init__(self) -> None:
        self.callback = None
        self.on_disconnect = None
        self.write_gatt_char = AsyncMock()
        self.disconnect = AsyncMock()

    async def start_notify(self, _char, callback) -> None:
        self.callback = callback


def _device(hass, entry, identifier):
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    return next(d for d in devices if (DOMAIN, identifier) in d.identifiers)


async def _wait(hass, condition) -> None:
    async with asyncio.timeout(3):
        while not condition():
            await asyncio.sleep(0.01)
    await hass.async_block_till_done()


async def test_full_cycle(hass, caplog) -> None:
    client = FakeClient()

    async def connect(_cls, _device, _name, disconnected_callback):
        client.on_disconnect = disconnected_callback
        return client

    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, title="TP980R", data={CONF_ADDRESS: ADDRESS})
    entry.add_to_hass(hass)
    with (
        patch(f"{MOD}.bluetooth.async_ble_device_from_address", return_value=MagicMock()),
        patch(
            f"{MOD}.bluetooth.async_last_service_info",
            side_effect=lambda *a, **k: MagicMock(time=time.monotonic()),
        ),
        patch(f"{MOD}.establish_connection", side_effect=connect),
        patch(f"{MOD}.close_stale_connections_by_address"),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await _wait(hass, lambda: client.write_gatt_char.await_count)
        client.write_gatt_char.assert_awaited_with(CHAR_WRITE, b"\x06", response=True)
        client.callback(None, bytearray(b"\x06\x03\x00"))
        client.callback(None, bytearray(WHITE))
        await hass.async_block_till_done()

        states = {s.entity_id: s.state for s in hass.states.async_all("sensor")}
        assert len(states) == 7, states
        assert states["sensor.tp980_battery"] == "100"
        assert states["sensor.tp980_probe_2_white_core"] == "77.7"
        assert states["sensor.tp980_probe_2_white_ambient"] == "120.0"
        assert states["sensor.tp980_probe_2_white_battery"] == "76"
        assert entry.data[CONF_PROBES] == [1]
        assert hass.states.get("binary_sensor.tp980_connectivity").state == "on"
        assert hass.states.get("binary_sensor.tp980_probe_2_white_connectivity").state == "on"
        booster = _device(hass, entry, ADDRESS)
        probe = _device(hass, entry, f"{ADDRESS}_probe2")
        assert booster.name == "TP980"
        assert probe.via_device_id == booster.id
        assert "deprecated" not in caplog.text

        # Probe stops sending.
        coordinator = entry.runtime_data
        coordinator._last_seen[1] -= 60
        coordinator.async_expire_probes()
        assert hass.states.get("sensor.tp980_probe_2_white_core").state == "unavailable"
        assert hass.states.get("sensor.tp980_battery").state == "100"
        assert hass.states.get("binary_sensor.tp980_probe_2_white_connectivity").state == "off"
        assert hass.states.get("binary_sensor.tp980_connectivity").state == "on"
        client.callback(None, bytearray(WHITE))
        assert hass.states.get("sensor.tp980_probe_2_white_core").state == "77.7"

        # Booster disconnects.
        client.on_disconnect(client)
        await _wait(hass, lambda: client.disconnect.await_count)
        assert hass.states.get("sensor.tp980_battery").state == "unavailable"
        assert hass.states.get("binary_sensor.tp980_connectivity").state == "off"
        assert hass.states.get("sensor.tp980_probe_2_white_core").state == "unavailable"

        # Booster is turned on again.
        writes = client.write_gatt_char.await_count
        await _wait(hass, lambda: client.write_gatt_char.await_count > writes)
        client.callback(None, bytearray(WHITE))
        assert hass.states.get("sensor.tp980_probe_2_white_core").state == "77.7"

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_stale_advertisement(hass) -> None:
    """Do not try to connect to a booster which stopped advertising."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS, title="TP980R", data={CONF_ADDRESS: ADDRESS})
    coordinator = TP980Coordinator(hass, entry, ADDRESS)
    with patch(f"{MOD}.bluetooth.async_last_service_info") as last:
        last.return_value = None
        assert not coordinator._async_is_advertising()
        last.return_value = MagicMock(time=time.monotonic() - 60)
        assert not coordinator._async_is_advertising()
        last.return_value = MagicMock(time=time.monotonic())
        assert coordinator._async_is_advertising()
        assert not coordinator._async_is_advertising()


async def test_flows(hass) -> None:
    info = MagicMock(address=ADDRESS)
    info.name = "TP980R"
    with patch("custom_components.tp980.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=info)
        assert result["step_id"] == "bluetooth_confirm"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["data"] == {CONF_ADDRESS: ADDRESS}

        with patch("custom_components.tp980.config_flow.async_discovered_service_info", return_value=[info]):
            result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
        assert result["reason"] == "no_devices_found"
