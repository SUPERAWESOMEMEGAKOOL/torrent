"""Three scripted demo scenes for the pitch. Each one uses a SIMULATED people count.

The page always labels them "demo · simulated", and they only change the answer for
the person who asked: everyone else keeps seeing the live Bluetooth count.
"""
DEMO_PACKED = 40   # fixed, so each scene gives the same result whatever PACKED_COUNT is

SCENES = {
    "arrive": {"people": 13, "to_venue": True,
               "title": "Arriving from Labrador Park MRT",
               "where": "13 people ahead on the Pasir Panjang Road footpath"},
    "lunch":  {"people": 3, "to_venue": False,
               "title": "Going out for lunch",
               "where": "only 3 people out on the main path"},
    "leave":  {"people": 46, "to_venue": False,
               "title": "Everyone leaving the event",
               "where": "46 people blocking the Pasir Panjang Road footpath"},
}
NAMES = ("none",) + tuple(SCENES)


def crowd_summary(name):
    """Looks like crowd.summary(), but simulated and clearly marked as a demo."""
    s = SCENES[name]
    level = min(1.0, s["people"] / DEMO_PACKED)
    return {"people": s["people"], "level": round(level, 2), "packed_count": DEMO_PACKED,
            "stale": False, "age_seconds": 0, "demo": True, "scene": name,
            "title": s["title"], "where": s["where"]}


def reverse_routes(result):
    """Arriving: walk MRT -> venue, so turn every route's map lines round."""
    for r in result["routes"].values():
        r["segments"] = [{**seg, "line": seg["line"][::-1]} for seg in reversed(r["segments"])]
    return result
