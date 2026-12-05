---
name: demo-ready-check
description: Use before submitting or pitching Torrent at the hackathon - freeze code, verify the 3 submission links, test on phones, fallbacks, backup video, rehearsal.
---

# Demo-ready check (Torrent)

Run at ~3:15 PM (submission due 4:00) and again before finals at 5:00. Report pass/fail with a one-line fix for each fail.

## 1. Freeze
- Commit and push; tag `demo`. From now on only fix crashes.

## 2. Submission links (must all pass)
- Cloud Run URL opens in a **private window** on mobile data and shows the map, routes and live count.
- GitHub repo is **public**, has README + MIT LICENSE, and contains no `.env`, keys or tokens (`git log -p | grep -i key` sanity check).
- Demo video (max 3 min) is uploaded with view access for anyone with the link.

## 3. End to end on the deployed app
- Mac sensor is posting to the Cloud Run URL (badge shows Live).
- Count jump -> main path turns red -> recommended route switches -> Gemini explanation updates.
- Bad input handled: empty request, nonsense text, Gemini error (template fallback shows), sensor stale (badge shows Stale).

## 4. Devices
- iPhone Safari + Android Chrome: fits without zooming, live updates arrive.

## 5. Fallbacks
- Phone hotspot tested with the Mac.
- Mac plugged in, sleep off, scanner running in its own terminal.
- Backup video open in a player for finals.

## 6. Pitch (3 min + 2 min Q&A)
- Hook: "You can see the crowd in front of you, not the one around the corner."
- Live moment: "Everyone turn on Bluetooth" - keep talking 10-20 s while counts rise.
- Ready answers: privacy (counts only, no addresses, no cameras), accuracy (devices -> estimated people, baseline subtracted), why Cloud Run + Gemini, how it scales (venue Wi-Fi, opt-in phones averaged per path segment, cheap sensors only for events).
