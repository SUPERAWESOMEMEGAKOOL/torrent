---
name: ble-crowd-sensor
description: Use when building, calibrating or debugging the Bluetooth (bleak/macOS) crowd-counting sensor that turns nearby device counts into crowd levels.
---

# Bluetooth crowd sensor

## Scan
- `found = await BleakScanner.discover(timeout=5.0, return_adv=True)` returns `{address: (device, adv)}`; use `adv.rssi`, `adv.local_name`, `adv.manufacturer_data`, `adv.service_uuids`, `adv.service_data`.
- For continuous counting, prefer `BleakScanner(detection_callback=...)` running all the time; keep `(timestamp, address, rssi, type)` in memory only.
- **Drop `rssi >= 20`**: macOS reports 127 when it has no reading.

## Count (the approach we settled on)
1. Keep adverts with `rssi >= RSSI_CUTOFF` (dBm; closer to 0 = nearer). -70 is roughly a few metres; use -65 in a busy hall.
2. Exclude clearly fixed types from the old prep repo (~/crowd-nav/scripts/device_types.py, reference only) (TV/display/speaker, computer, beacon). Keep "unknown": many Android phones land there.
3. Count distinct addresses in the last `SMOOTHING_SECONDS` (~20 s), then an exponential moving average.
4. Subtract the room's empty **baseline** (measure at the venue in the morning).
5. Crowd level = `min(1, max(0, count - baseline) / packed_count)`; `packed_count` calibrated on site.
6. POST only the number to the server. Never log, store or send addresses or names.

## Calibrate
- `python scripts/ble_scan.py --watch --types` for 2 minutes at the venue -> baseline.
- `python scripts/ble_scan.py --watch --types --log data/<place>.csv` in quiet vs busy places to compare.
- To measure a known device's signal, it must advertise BLE with a name (earbuds, watch, or the nRF Connect app's Advertiser on a phone). A Galaxy's "visible as" name is classic Bluetooth and isn't seen by BLE scans.

## Known quirks (seen on the user's Mac)
- Home baseline: ~6-7 within -70 dBm, 25-49 heard in total; counts jump +/-2-3 between scans.
- Addresses rotate every few minutes: count a window, never track devices.
- One gadget can send several adverts (e.g. headphones by name + Google Fast Pair).
- Apple Find My (0x12) comes from AirTags and from sleeping/offline Apple devices.
- Android phones often advertise almost nothing -> "unknown" or invisible; type-based people counts undercount.
- Some phones only advertise occasionally after Bluetooth is switched on: allow 10-20 s for counts to rise in the demo.
- macOS needs Bluetooth permission for whichever app runs Python (Terminal, or VS Code's integrated terminal).

## Debug order
Bluetooth on? Permission granted for this app? venv active (`(.venv)` in prompt)? `ble_scan.py` hears anything? Cutoff too strict? Server receiving POSTs? Zone mapped to this sensor id?
