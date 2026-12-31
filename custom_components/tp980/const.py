"""Constants for the ThermoPro TP980 integration."""

DOMAIN = "tp980"
CONF_PROBES = "probes"

CHAR_NOTIFY = "0000ff01-0000-1000-8000-00805f9b34fb"
CHAR_WRITE = "0000ff02-0000-1000-8000-00805f9b34fb"

LOCAL_NAME_PREFIX = "TP980"

# Seconds without a frame before a probe is considered gone.
PROBE_TIMEOUT = 30
# Seconds between booster battery queries.
BATTERY_INTERVAL = 30
# After power on the booster advertises only for about 25 seconds, then it gives up
# on Bluetooth and switches to Wi-Fi. Look for it often and connect immediately.
ADVERTISEMENT_POLL = 1
ADVERTISEMENT_MAX_AGE = 10
