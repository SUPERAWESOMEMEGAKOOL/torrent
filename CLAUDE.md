# Torrent - project context for Claude Code

**Torrent: walk around the rush.** A walking route from the event venue to Labrador Park MRT that avoids the crowd, where the crowd is measured live by a Bluetooth people count from the user's Mac.

## Event and hard rules (JustBuildLah, Sat 5 Dec 2026, Google Singapore)
- Solo entry. Gemini 4 hackathon (any harness allowed, including Claude Code).
- **Start from scratch at the event.** The old prep repo `~/crowd-nav` (private) is reference only for ideas and the calibration script - do not copy code from it into this repo.
- **Deploy the working project to Cloud Run.**
- If the app sends, publishes or changes a record, the user must review and approve first.
- Use public, permissioned or clearly labelled sample inputs.
- Public GitHub repo with an approved open-source license (add MIT). **No API keys or private data in the repo.**
- **Submission due 4:00 PM:** demo video (max 3 min), public GitHub repo, live Cloud Run URL. All three must open in a private browser window without asking for access.
- Timeline today: building 10:45-12:00 and 1:00-3:30, lunch 12-1, deploy and submit 3:30-4:00, prelims judged asynchronously from 3:30, finals pitches from 5:00 (3 min pitch/demo + 2 min Q&A).
- **Judging criteria:** (1) use of Gemini and Google services, (2) technical merit - how you verify results and handle unexpected input, (3) execution - the core task runs end to end on the deployed project, (4) wow factor.
- $50 Google Cloud credits available (QR at venue, personal Gmail). Wi-Fi: ALPHABET-GUEST.

## The product (keep it this simple)
- One route: **venue (Mapletree Business City, 70 Pasir Panjang Rd) -> Labrador Park MRT.**
- The Mac counts people in the event hall via Bluetooth and posts the number to Cloud Run. **Treat that count as the current crowd on the main walking path to the MRT.** Do NOT frame it as a prediction or forecast.
- The app shows the fastest route and a calmer alternative, recommends one, and Gemini explains why in one sentence.
- Stage moment: "Everyone turn on Bluetooth" -> count jumps -> main path turns red -> recommended route switches on every judge's phone.
- Privacy line: counts only, never device addresses or names, no cameras.

## Architecture
```
Mac (sensor/scanner.py, bleak) --POST /sensor {count}, X-Sensor-Token--> Cloud Run (FastAPI)
Cloud Run: stores latest count + time, crowd model, routing (networkx), Gemini calls, serves the page
Judges' phones --> Cloud Run URL (Leaflet + OSM page, polls every 3 s)
```
- Crowd level = min(1, people / PACKED_COUNT) applied to the main route's segments. No update for 2 min -> "stale" badge (never pretend stale data is live).
- Edge cost = length * (1 + k * crowd). Calmer route recommended only if it meaningfully cuts crowd exposure.
- Walking graph: osmnx `network_type="walk"` around the venue and Labrador Park MRT, **downloaded once and saved to `data/graph.graphml`, committed and loaded from file** (a 600 m download took ~4 min; Cloud Run must never download at startup). Normalise to an undirected simple graph keeping the shortest parallel edge.
- Gemini: free-text request -> JSON (speed vs calm, constraints); one-sentence explanation. Template fallback on any error/rate limit. Free-tier key from Google AI Studio unless the event provides Gemini 4 access.
- Sensor endpoint protected by a shared secret token (technical merit point).
- Page: Leaflet + OpenStreetMap tiles (free, no key). No Google Maps API. No React.
- Stretch only if everything else works: Peek view (cartoon characters = smoothed count, label "1 character = 1 anonymous device, positions illustrative", original art only).

## Bluetooth facts learned during prep (on the user's MacBook Air)
- bleak on macOS works; the app running Python (Terminal or VS Code) needs Bluetooth permission.
- macOS reports **RSSI 127** when it has no reading: drop `rssi >= 20`.
- Home baseline: ~6-7 devices within -70 dBm; counts jump +/-2-3 between scans -> smooth over ~20 s.
- Android phones often advertise almost nothing (show as unknown); one gadget can send several adverts; Apple Find My adverts also come from sleeping Apple devices. So: count everything above the cutoff, exclude obviously fixed devices (TV/display/speaker, computers, beacons), subtract the room's empty baseline, divide by ~1.3 devices per person.
- -70 dBm is roughly a few metres; in a busy hall try -65.
- Some phones take 10-20 s to show up after Bluetooth is switched on - keep talking during the stage moment.
- The user is logging the hall now with `~/crowd-nav/scripts/ble_scan.py --watch --types --log data/hall.csv` (old repo) to pick the cutoff and PACKED_COUNT.

## Machines
- **MacBook Air** is the main machine (builds, deploys, runs the sensor). Python 3.12 from Homebrew (system 3.9 is too old). Always use a venv in the project folder; prompt must show `(.venv)`.
- zsh shell. Activate with `source .venv/bin/activate`.
- `gcloud` CLI needed for Cloud Run (`brew install --cask google-cloud-sdk`, `gcloud init`).

## Plan (times are targets)
| Time | Step |
|---|---|
| 11:40-12:30 | Project setup, cached graph, /sensor, crowd model, routing - test locally |
| 12:30-13:15 | Page with map, routes, live count (eat while coding) |
| 13:15-14:00 | Dockerfile, deploy to Cloud Run, point the sensor at the Cloud Run URL |
| 14:00-14:45 | Gemini request parsing + explanation, fallbacks |
| 14:45-15:30 | Polish, input handling, README, MIT license, Peek only if ahead |
| 15:30-16:00 | Record video, make repo public, test 3 links in a private window, submit |
Rules: deploy early; working before flashy; commit and push after every step; last 30 minutes only fix crashes. Keep the Mac scanning all afternoon (plugged in, sleep off) so judges see live data.

## How to work with this user
- Learning as they go: plain explanations, exact commands, one step at a time, say which terminal/folder.
- They paste terminal output; check for common slips (venv not active, wrong folder, placeholders typed literally).
- Small readable code - they must explain it to judges.
- Never commit `.env` or keys.
