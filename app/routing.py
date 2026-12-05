"""Fastest route vs calmer route, and which one to recommend.

Edge cost = length * (1 + K * crowd). Crowd is 0 (empty) to 1 (packed).
"""
import networkx as nx

from app.crowd import edge_key

K = 4                    # how strongly crowd makes a path "feel longer"
WALK_M_PER_MIN = 80      # normal walking speed (4.8 km/h)

# How much the calmer route must cut crowd exposure (0-1) before we recommend it,
# and the most extra minutes we accept for it. Gemini can change the preference.
# Sticky recommendation ("hysteresis"): a noisy count near the line must not make the
# advice flip. Switch to calmer only when the cut is clearly above min_cut, and back
# to fastest only when it is clearly below. 0.04 is about 3 people at PACKED_COUNT 40.
STICKY = 0.04

RULES = {
    "speed":    {"min_cut": 0.50, "max_extra_min": 2},
    "balanced": {"min_cut": 0.20, "max_extra_min": 6},
    "calm":     {"min_cut": 0.05, "max_extra_min": 12},
}


def _cost_fn(crowd_by_edge, level_override=None):
    def cost(u, v, data):
        crowd = crowd_by_edge.get(edge_key(u, v), 0.0)
        if level_override is not None and crowd_by_edge.get(edge_key(u, v)) is not None:
            crowd = level_override
        return data["length"] * (1 + K * crowd)
    return cost


def describe(g, nodes, crowd_by_edge):
    """Length, minutes, crowd exposure and map line of one route."""
    metres = 0.0
    crowded_metres = 0.0
    line = []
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
        line.extend(coords if not line else coords[1:])
    return {
        "metres": round(metres),
        "minutes": round(metres / WALK_M_PER_MIN, 1),
        "crowd": round(crowded_metres / metres, 2) if metres else 0.0,  # 0-1, length-weighted
        "line": line,                                                   # [[lat, lon], ...]
    }


def via_street(g, nodes, other_nodes):
    """The named street this route uses most that the other route does not: 'via ...'."""
    other = {edge_key(a, b) for a, b in zip(other_nodes, other_nodes[1:])}
    metres = {}
    for a, b in zip(nodes, nodes[1:]):
        name = g[a][b].get("name", "")
        if name and edge_key(a, b) not in other:
            metres[name] = metres.get(name, 0) + g[a][b]["length"]
    return max(metres, key=metres.get) if metres else "footpaths"


def _dist2(p, q):
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


def plan(g, start, end, main_edges, level, preference="balanced", max_minutes=None, previous=None):
    """Return the fastest route, the calmer route and the recommendation.

    previous: the last recommendation for the same settings ("fastest"/"calmer"/None).
    """
    rules = RULES.get(preference, RULES["balanced"])
    crowd_by_edge = {key: level for key in main_edges}

    fast_nodes = nx.shortest_path(g, start, end, weight="length")
    # The calmer route is the cheapest walk when the main path is packed (crowd = 1).
    # So it is always the same street, and the map does not jump when the count changes.
    # Its crowd exposure and minutes below still use the real, live crowd.
    calm_nodes = nx.shortest_path(g, start, end, weight=_cost_fn(crowd_by_edge, level_override=1.0))

    fastest = describe(g, fast_nodes, crowd_by_edge)
    calmer = describe(g, calm_nodes, crowd_by_edge)
    fastest["via"] = via_street(g, fast_nodes, calm_nodes)
    calmer["via"] = via_street(g, calm_nodes, fast_nodes)

    cut = fastest["crowd"] - calmer["crowd"]
    extra = calmer["minutes"] - fastest["minutes"]
    limit = rules["max_extra_min"]
    if max_minutes is not None:
        limit = min(limit, max_minutes - fastest["minutes"])

    if calm_nodes == fast_nodes:
        choice, reason = "fastest", "same_route"
    elif cut < rules["min_cut"] + (-STICKY if previous == "calmer" else STICKY if previous == "fastest" else 0):
        # Either the main path is quiet, or avoiding it does not help enough for this preference.
        choice, reason = "fastest", ("crowd_low" if fastest["crowd"] < 0.3 else "small_gain")
    elif extra > limit:
        choice, reason = "fastest", "calmer_too_slow"
    else:
        choice, reason = "calmer", "avoids_crowd"

    return {
        "fastest": fastest,
        "calmer": calmer,
        "recommended": choice,
        "reason": reason,          # a code; Gemini turns it into a sentence in step 5
        "crowd_cut": round(cut, 2),
        "extra_minutes": round(extra, 1),
        "preference": preference if preference in RULES else "balanced",
    }
