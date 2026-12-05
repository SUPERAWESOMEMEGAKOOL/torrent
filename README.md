# Torrent

**Walk around the rush.** Torrent shows a walking route from Mapletree Business City (70 Pasir Panjang Rd) to Labrador Park MRT that avoids the crowd. A laptop in the event hall counts nearby Bluetooth devices. Torrent treats that live count as the crowd on the main walking path. When the path fills up, the recommended route changes on every phone that has the page open.

**Live app:** https://torrent-6a7d2xnn5q-as.a.run.app (scan the QR code in the first screenshot)

![Torrent recommending the hybrid route with 15 people on the main path](docs/hybrid.png)

## What it does

- **Three routes, one shown at a time.** *Fast* (859 m, about 11 min), *hybrid* (880 m, about 11 min, 31% less crowd than fast) and *calm* (936 m, about 12 min, via Alexandra Road). Parts of the route on the busy main path are coloured by the crowd: green, amber or red.
- **Live crowd.** A big count and a grid of 40 dots. The badge says LIVE while counts arrive. After 2 minutes with no update it says *stale*, and Torrent never shows stale data as live.
- **Gemini understands you.** Type or speak a request, for example "I'm late", "I hate crowds", "I need to be there in 10 minutes" or "compare the routes". Gemini turns it into settings and explains the recommendation in one sentence. The page can read that sentence out loud, and it has a mute button.
- **Compare.** All three routes are shown together on the map, with bars for time, distance and crowd.
- **3D street view.** One small figure for each person counted, walking along a generic street. The figures' visors take the crowd colour.

![Compare view: all three routes with time, distance and crowd](docs/compare.png)

![3D street view: one figure per person counted](docs/street-3d.png)

## How it works

```
Mac (sensor/scanner.py, bleak) --POST /sensor {count}, X-Sensor-Token--> Cloud Run (FastAPI)
Cloud Run: latest count, crowd model, routing (networkx), Gemini, serves the page
Phones --> Cloud Run URL (Leaflet + OpenStreetMap page, asks for updates every 3 s)
```

1. **Count.** [sensor/scanner.py](sensor/scanner.py) listens for Bluetooth adverts nearer than −55 dBm. It ignores fixed devices (TVs, speakers, computers, beacons), counts the different devices heard in the last 20 s, smooths the number and divides it by 1.3 devices per person. It sends **one number** every 10 s.
2. **Crowd level** = min(1, people ÷ PACKED_COUNT). We measured the hall at several signal cut-offs to choose −55 dBm and PACKED_COUNT = 40.
3. **Routes.** The walking map comes from OpenStreetMap (osmnx). It was downloaded once and saved in [data/graph.graphml](data/graph.graphml), so the server never downloads it. Each route is the shortest walk when the main path "feels" longer by a fixed amount (fast 0×, hybrid 0.3×, calm 4×), so the routes never jump around on the map.
4. **Recommendation.** Score = minutes × (1 + weight × share of the walk on the main path × level²). The weight comes from what you asked for (in a hurry 0.5, normal 2, avoid crowds 6). The lowest score wins. A *sticky* rule keeps the current advice unless another route is clearly better, so a noisy count does not make the advice flip back and forth.
5. **Gemini** (`gemini-4-hydrogen`, via the `google-genai` SDK) has two jobs: (a) text or a voice recording → JSON settings, checked against a schema; (b) a one-sentence explanation that uses only the numbers it is given.

## Checking results and handling unexpected input

- **Every Gemini call has a fallback.** If there is no key, a rate limit, a timeout (10 s) or an unusable answer, keyword rules and template sentences take over. The page says which one answered ("explained by gemini" or "explained by template").
- **Gemini's answers are checked.** It must return valid JSON, the preference must be one of three values, and a time limit outside 1–120 min is ignored. The user's text is treated as data, not as instructions.
- **Inputs are checked.** The sensor endpoint needs a shared secret token (compared in constant time) and accepts only a whole number from 0 to 5000. Requests are limited to 1000 characters. Voice clips must be WAV files and smaller than 1.5 MB.
- **Phones never wait for Gemini.** The page asks for updates every 3 s. Each poll returns the template sentence at once, and Gemini works in the background; its sentence is cached and shown on the next poll.
- **Stale data is labelled.** No update for 2 minutes → the badge says *stale*, and the explanation always uses the template.

### Demo scenes

For the pitch, three scripted scenes can be started by typing or saying a prompt. Their counts are **simulated and always labelled "demo"**, and they change the answer only for the person who asked.

| Prompt | Simulated crowd | Torrent picks |
|---|---|---|
| "I just arrived at Labrador Park MRT, take me to the venue" | 13 people (walk goes MRT → venue) | hybrid |
| "I want to go out for lunch" | 3 people | fast |
| "We're leaving the event now" | 46 people | calm |

Backup links: `/#arrive`, `/#lunch`, `/#leave`.

## Privacy

Counts only. Device addresses stay in the laptop's memory for 20 s, only to avoid counting the same device twice. They are never printed, saved or sent. No names, no cameras. The 3D figures are illustrative: the number is real, but where each figure walks is random.

## Run it yourself

```zsh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # put your own Gemini key and a SENSOR_TOKEN in .env
uvicorn app.main:app --reload   # open http://localhost:8000
python sensor/scanner.py --dry-run   # Mac only: shows counts, sends nothing
```

Deploy to Google Cloud Run with `./deploy.sh` (region asia-southeast1, one instance that always stays on).

Built with FastAPI, networkx, osmnx, Leaflet, OpenStreetMap, Three.js, bleak and Gemini, on Google Cloud Run.

## License

MIT - see [LICENSE](LICENSE). Map data © OpenStreetMap contributors.
