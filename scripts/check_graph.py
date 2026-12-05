"""Quick test: load the saved graph and find the shortest walk venue -> MRT."""
import sys
from pathlib import Path

import networkx as nx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.graph import load_graph, nearest_node  # noqa: E402
from app.places import MRT, VENUE  # noqa: E402

g = load_graph()
print(f"Loaded {len(g)} points, {g.number_of_edges()} paths (simple undirected: {type(g).__name__})")
start, end = nearest_node(g, *VENUE), nearest_node(g, *MRT)
path = nx.shortest_path(g, start, end, weight="length")
metres = nx.path_weight(g, path, weight="length")
print(f"Shortest walk venue -> Labrador Park MRT: {metres:.0f} m, about {metres / 80:.0f} min at 80 m/min")
