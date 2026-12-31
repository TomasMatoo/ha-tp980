# ThermoPro TP980 (TempSpike Pro) for Home Assistant

Local readings from the ThermoPro / TempPro TP980 wireless meat thermometer over Bluetooth. No cloud.

There are two ways to use it. Pick one, the booster accepts only one Bluetooth connection.

| | Custom integration | ESPHome config |
|---|---|---|
| Status | **Early version**, tested with one booster through an ESPHome Bluetooth proxy | Works, used while grilling |
| Hardware | Any Bluetooth adapter or ESPHome Bluetooth proxy that Home Assistant can use | A dedicated ESP32-S3 (tested on M5Stack AtomS3U) |
| Folder | `custom_components/tp980` | `esphome/tp980.yaml` |

## What you get

- For each probe: core (lowest internal temperature), ambient, tip, middle and rear temperature, battery
- Booster battery (the booster only reports 0 to 3 bars)
- Connectivity of the booster (integration only) and of each probe

## Custom integration

1. Settings → Marketplace → Add from link → `TomasMatoo/ha-tp980`. On Home Assistant older than 2026.11 use HACS instead: ⋮ → Custom repositories, type Integration.
2. Install it and restart Home Assistant.
3. Turn off Bluetooth on your phone or close the TempPro app, then turn on the booster.
4. Settings → Devices & services. The booster should be discovered as `TP980R`.
5. If no data shows up, turn the booster off and on again.

Probes are added when they send data for the first time, so take them out of the charger.

## ESPHome

1. Find the Bluetooth MAC of your booster, for example with nRF Connect. It is advertised as `TP980R`.
2. Copy `esphome/tp980.yaml` into ESPHome Builder, set `base_mac` and keep your own `api:` and `ota:` sections.
3. Install it on the ESP32. The LED blinks green when probe data is coming in and blue when it is not.

## Limitations

- One Bluetooth connection at a time. While it is in use, the TempPro app shows no live data, not even over Wi-Fi.
- After power on the booster advertises over Bluetooth only for about 25 seconds, then it switches to Wi-Fi. After a lost connection it can usually be reached again for a short time. If it does not reconnect, turn it off and on.
- Probe battery is calculated from its voltage. The empty end was measured on one probe, the full end is an estimate.
- The custom integration was tested with the white probe, the ESPHome config with black and white. Yellow and red should work the same way.

The protocol is described in [docs/protocol.md](docs/protocol.md).

## Disclaimer

Not affiliated with ThermoPro or TempPro. The protocol was decoded from the author's own device with the help of an AI assistant. Do not rely on it as the only check of food safety.
