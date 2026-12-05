"""Torrent Mac sensor: count nearby Bluetooth devices, turn them into people, send the number.

Run:   python sensor/scanner.py            (sends to SERVER_URL every 10 s)
       python sensor/scanner.py --dry-run  (prints counts only, sends nothing)

Privacy: device addresses stay in memory for 20 s only. They are never printed,
saved or sent. Only one number (people) leaves this Mac.
"""
import argparse
import asyncio
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from bleak import BleakScanner
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SERVER_URL = os.getenv("SERVER_URL", "http://localhost:8000").rstrip("/")
SENSOR_TOKEN = os.getenv("SENSOR_TOKEN", "")
RSSI_CUTOFF = int(os.getenv("RSSI_CUTOFF", "-70"))   # dBm: nearer than this counts
BASELINE = float(os.getenv("BASELINE", "0"))         # devices in the empty room
DEVICES_PER_PERSON = 1.3                             # phone + watch + earbuds...
WINDOW_SECONDS = 20                                  # count devices heard in the last 20 s
SEND_EVERY = 10                                      # seconds between reports
SMOOTHING = 0.5                                      # 0-1: higher = reacts faster

APPLE = 0x004C
MICROSOFT = 0x0006                                   # Windows PCs advertise with this
EDDYSTONE_UUID = "0000feaa-0000-1000-8000-00805f9b34fb"
# Whole words in a device name that mean "fixed device" (matched anywhere, any case)
FIXED_NAMES = re.compile(
    r"\b(tv|display|monitor|speaker|soundbar|printer|beacon|macbook|imac|mac mini|laptop|"
    r"desktop|pc|chromecast|homepod|echo dot|echo show|sonos|projector)\b", re.IGNORECASE)


def is_fixed_device(adv):
    """True for things that do not walk around: TVs, speakers, computers, beacons."""
    if FIXED_NAMES.search(adv.local_name or ""):
        return True
    if MICROSOFT in adv.manufacturer_data:
        return True                                  # Windows computer
    apple = adv.manufacturer_data.get(APPLE, b"")
    if apple[:1] in (b"\x02", b"\x09"):
        return True                                  # iBeacon, or Apple TV / AirPlay target
    if EDDYSTONE_UUID in [u.lower() for u in adv.service_uuids]:
        return True                                  # Eddystone beacon
    return False


class Counter:
    def __init__(self):
        self.last_seen = {}      # address -> time last heard (memory only)
        self.smoothed = None
        self.heard_total = 0     # for the printout: every advert, any strength

    def on_advert(self, device, adv):
        rssi = adv.rssi
        if rssi is None or rssi >= 20:              # macOS says 127 when it has no reading
            return
        self.heard_total += 1
        if rssi < RSSI_CUTOFF or is_fixed_device(adv):
            return
        self.last_seen[device.address] = time.time()

    def devices_now(self):
        cutoff = time.time() - WINDOW_SECONDS
        self.last_seen = {a: t for a, t in self.last_seen.items() if t >= cutoff}
        return len(self.last_seen)

    def people(self):
        devices = self.devices_now()
        if self.smoothed is None:
            self.smoothed = devices
        self.smoothed = SMOOTHING * devices + (1 - SMOOTHING) * self.smoothed
        people = max(0.0, self.smoothed - BASELINE) / DEVICES_PER_PERSON
        return devices, round(people)


def send(people):
    """POST {"count": people} to the server. Returns a short status text."""
    req = urllib.request.Request(
        SERVER_URL + "/sensor",
        data=json.dumps({"count": people}).encode(),
        headers={"Content-Type": "application/json", "X-Sensor-Token": SENSOR_TOKEN},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return f"sent ({r.status})"
    except urllib.error.HTTPError as e:
        hint = " - check SENSOR_TOKEN matches the server" if e.code == 401 else ""
        return f"server said {e.code}{hint}"
    except Exception as e:  # no Wi-Fi, server down... try again next time
        return f"not sent ({type(e).__name__}) - will retry"


async def main(dry_run):
    if not dry_run and not SENSOR_TOKEN:
        raise SystemExit("SENSOR_TOKEN is empty. Put it in .env first.")
    counter = Counter()
    print(f"Torrent sensor: cutoff {RSSI_CUTOFF} dBm, baseline {BASELINE:g}, "
          f"{'DRY RUN (nothing sent)' if dry_run else 'sending to ' + SERVER_URL}")
    print(f"Listening for {WINDOW_SECONDS} s before the first count...")
    scanner = BleakScanner(detection_callback=counter.on_advert)
    try:
        await scanner.start()
    except Exception as e:
        raise SystemExit(f"Can't start Bluetooth ({e}). Is Bluetooth on, and does this app "
                         "have Bluetooth permission (System Settings > Privacy & Security > Bluetooth)?")
    try:
        await asyncio.sleep(WINDOW_SECONDS)       # fill the first window before reporting
        while True:
            devices, people = counter.people()
            status = "dry run" if dry_run else await asyncio.to_thread(send, people)
            print(f"{time.strftime('%H:%M:%S')}  devices nearby {devices:3d}  "
                  f"smoothed {counter.smoothed:5.1f}  people {people:3d}  "
                  f"(adverts heard: {counter.heard_total})  {status}")
            counter.heard_total = 0
            await asyncio.sleep(SEND_EVERY)
    finally:
        await scanner.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Torrent Bluetooth people counter")
    parser.add_argument("--dry-run", action="store_true", help="print counts, send nothing")
    try:
        asyncio.run(main(parser.parse_args().dry_run))
    except KeyboardInterrupt:
        print("\nStopped.")
