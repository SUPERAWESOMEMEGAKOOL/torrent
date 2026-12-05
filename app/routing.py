"""Three walking routes - fast, hybrid, calm - and which one to recommend.

Each route is the cheapest walk when the busy main path "feels" longer:
    cost of a path piece = length * (1 + PENALTY * on_main_path)
Then every route gets a score with the LIVE crowd, and the lowest score wins.
"""
import networkx as nx

from app.crowd import edge_key

WALK_M_PER_MIN = 80      # normal walking speed (4.8 km/h)

# How much longer the main path "feels" when we look for each route.
PENALTY = {"fastest": 0.0, "hybrid": 0.3, "calmer": 4.0}
ORDER = ["fastest", "hybrid", "calmer"]

# Score = minutes * (1 + WEIGHT * crowd_share * level^2).
# level^2: a half-full path feels a quarter as bad as a packed one, so a few
# people do not push you off the fastest way. Gemini sets the preference.
WEIGHT = {"speed": 0.5, "balanced": 2.0, "calm": 6.0}

# Sticky recommendation: only switch when the new best is clearly better
# (by this many score-minutes), so a noisy count does not flip the advice.
STICKY = 0.2


def describe(g, nodes, crowd_by_edge):
    """Length, minutes, crowd exposure and map lines of one route."""
    metres = 0.0
    crowded_metres = 0.0
    segments = []            # [{"crowd": 0-1, "line": [[lat, lon], ...]}] for colouring the map
    for a, b in zip(nodes, nodes[1:]):
        data = g[a][b]
        crowd = crowd_by_edge.get(edge_key(a, b), 0.0)
        metres += data["length"]
        crowded_metres += data["length"] * crowd
        coords = data["coords"]
        # Each piece's coords may be stored in either direction: make it follow the walk.
        start = [g.nodes[a]["y"], g.nodes[a]["x"]]
        if _dist2(coords[0], start) > _dist2(coords[-1], start):
            coords = coords[::-1]
        if segments and segments[-1]["crowd"] == crowd:
            segments[-1]["line"].extend(coords[1:])
        else:
            segments.append({"crowd": crowd, "line": list(coords)})
    return {
        "metres": round(metres),
        "minutes": round(metres / WALK_M_PER_MIN, 1),
        "crowd": round(crowded_metres / metres, 2) if metres else 0.0,  # 0-1, length-weighted
        "segments": segments,
    }


def via_street(g, nodes, other_nodes, taken=()):
    """The named street this route uses most that the other route does not: 'via ...'.
    Names already used by another route are skipped, so every route reads differently."""
    other = {edge_key(a, b) for a, b in zip(other_nodes, other_nodes[1:])}
    metres = {}
    for a, b in zip(nodes, nodes[1:]):
        name = g[a][b].get("name", "")
        if name and name not in taken and edge_key(a, b) not in other:
            metres[name] = metres.get(name, 0) + g[a][b]["length"]
    return max(metres, key=metres.get) if metres else "side footpaths"


def _dist2(p, q):
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


def find_routes(g, start, end, main_edges):
    """The three node lists. They depend only on the map, so we compute them once."""
    routes = {}
    for name in ORDER:
        p = PENALTY[name]
        routes[name] = nx.shortest_path(
            g, start, end,
            weight=lambda u, v, d, p=p: d["length"] * (1 + p * (edge_key(u, v) in main_edges)))
    return routes


def score(route, level, preference):
    share = route["crowd"] / level if level > 0 else 0.0   # part of the walk on the main path
    return route["minutes"] * (1 + WEIGHT[preference] * share * level ** 2)


def plan(g, node_lists, main_edges, level, preference="balanced", max_minutes=None, previous=None):
    """Describe all three routes with the live crowd and pick one.

    previous: the last recommendation for the same settings (for the sticky rule).
    """
    if preference not in WEIGHT:
        preference = "balanced"
    crowd_by_edge = {key: level for key in main_edges}
    fast_nodes = node_lists["fastest"]
    routes = {}
    for name in ORDER:
        r = describe(g, node_lists[name], crowd_by_edge)
        r["score"] = round(score(r, level, preference), 2)
        routes[name] = r
    taken = []
    for name in ["fastest", "calmer", "hybrid"]:   # hybrid last: it borrows from both
        compare_with = node_lists["calmer"] if name == "fastest" else fast_nodes
        routes[name]["via"] = via_street(g, node_lists[name], compare_with, taken)
        taken.append(routes[name]["via"])
    for name in ORDER:
        routes[name]["extra_minutes"] = round(routes[name]["minutes"] - routes["fastest"]["minutes"], 1)

    # Routes that fit the time limit (the fastest one always stays possible).
    allowed = [n for n in ORDER if max_minutes is None or routes[n]["minutes"] <= max_minutes] or ["fastest"]
    best = min(allowed, key=lambda n: routes[n]["score"])
    if previous in allowed and routes[previous]["score"] <= routes[best]["score"] + STICKY:
        best = previous   # not clearly better: keep the advice steady

    if best == "fastest":
        reason = "quiet" if level < 0.2 else "speed_first"
    elif best == "hybrid":
        reason = "balance"
    else:
        reason = "avoid_crowd"
    if max_minutes is not None and len(allowed) < len(ORDER):
        better_but_slow = min(ORDER, key=lambda n: routes[n]["score"])
        if better_but_slow not in allowed:
            reason = "time_limit"

    return {
        "routes": routes,
        "order": ORDER,
        "recommended": best,
        "reason": reason,          # a code; Gemini turns it into a sentence
        "preference": preference,
        "max_minutes": max_minutes,
    }
