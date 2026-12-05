"""Load the saved walking graph. Never downloads anything."""
import json
import math
from pathlib import Path

import networkx as nx

GRAPH_FILE = Path(__file__).resolve().parent.parent / "data" / "graph.graphml"


def load_graph(path=GRAPH_FILE):
    """Read data/graph.graphml and turn the 'coords' text back into a list."""
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Run: python scripts/build_graph.py")
    g = nx.read_graphml(path, node_type=int)
    for _, _, data in g.edges(data=True):
        data["coords"] = json.loads(data["coords"])
    return g


def distance_m(lat1, lon1, lat2, lon2):
    """Straight-line distance in metres between two points."""
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest_node(g, lat, lon):
    """The graph point closest to (lat, lon)."""
    return min(g.nodes, key=lambda n: distance_m(lat, lon, g.nodes[n]["y"], g.nodes[n]["x"]))
