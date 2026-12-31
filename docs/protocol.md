# TP980 booster BLE protocol

Decoded on booster firmware V1.1.7, advertised name `TP980R`. Readings are not in the advertisements, an active connection is required. After power on the booster was seen advertising for about 25 seconds, then it stops.

## GATT

Service `93bb7cab-eb14-c5a9-2354-a24f4df9330f`

| Characteristic | Access | Use |
|---|---|---|
| `FF01` | notify | data and replies |
| `FF02` | write | commands |
| `FF03` | read | firmware version, for example `V1.1.7` |

**Do not write to service `1d14d6ee-fd63-4fa1-bfa4-8f47b42119f0`.** It is the Silicon Labs OTA firmware update service.

## Probe frame

18 bytes on `FF01`, sent without polling.

| Bytes | Type | Meaning |
|---|---|---|
| 0 | uint8 | `0x20` |
| 1 | uint8 | probe index: 0 black, 1 white, 2 yellow, 3 red |
| 2-3 | uint16 LE | ambient, °C = (v - 86) / 1.8 |
| 4-5 | uint16 LE | probe battery in mV |
| 6-9 | float LE | tip, °C = (v - 86) / 1.8 |
| 10-13 | float LE | middle, same formula |
| 14-17 | float LE | rear, same formula |

The internal temperature in the app matches the lowest of the three internal sensors.

Example: `20 01 2E 01 12 0A 33 F3 6A 43 33 F3 61 43 33 83 62 43` is the white probe, ambient 120.0 °C, 2578 mV, internal 82.7 / 77.7 / 78.1 °C.

## Booster battery

Write `06` to `FF02`. The reply on `FF01` is `06 03 00`. The second byte is the number of battery bars, only 3 (full) was seen so far. The third byte is unknown.

## Other frames seen while the TempPro app was connected

| Frame | Meaning |
|---|---|
| `54 01` + 6 bytes + ASCII | Wi-Fi MAC and device ID |
| `52 01 00 06` + ASCII | Wi-Fi network name |
| `12 01 01`, `52 01 00 05`, `1A 00 08`, `1A 01 06`, `1A 02 00`, `1A 03 00`, `04`, `09` | unknown |
