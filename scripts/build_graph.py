"""Download the walking graph ONCE and save it to data/graph.graphml.

Run on your Mac (not on Cloud Run):  python scripts/build_graph.py
It can take a few minutes. After that, the app loads the saved file.
"""
import json
import sys
from pathlib import Path

import networkx as nx
import osmnx as ox

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.places import MRT, VENUE  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "data" / "graph.graphml"
PAD = 0.004  # about 450 m of extra map around the two places


def main():
    lats = [VENUE[0], MRT[0]]
    lons = [VENUE[1], MRT[1]]
    bbox = (min(lons) - PAD, min(lats) - PAD, max(lons) + PAD, max(lats) + PAD)  # left, bottom, right, top
    print("Downloading walking paths from OpenStreetMap...")
    multi = ox.graph_from_bbox(bbox, network_type="walk", simplify=True)
    print(f"Downloaded {len(multi)} points, {multi.number_of_edges()} path pieces")

    # Make one simple undirected graph: keep only the shortest edge between two points.
    g = nx.Graph()
    for node, data in multi.nodes(data=True):
        g.add_node(node, x=float(data["x"]), y=float(data["y"]))
    for u, v, data in multi.edges(data=True):
        if u == v:
            continue  # skip loops
        length = float(data["length"])
        if g.has_edge(u, v) and g[u][v]["length"] <= length:
            continue
        if "geometry" in data:
            coords = [[round(y, 6), round(x, 6)] for x, y in data["geometry"].coords]
        else:
            coords = [[multi.nodes[u]["y"], multi.nodes[u]["x"]], [multi.nodes[v]["y"], multi.nodes[v]["x"]]]
        name = data.get("name", "")
        if isinstance(name, list):
            name = " / ".join(name)
        g.add_edge(u, v, length=length, coords=json.dumps(coords), name=str(name))

    # Keep only the biggest connected piece, so every point can reach the MRT.
    biggest = max(nx.connected_components(g), key=len)
    g = g.subgraph(biggest).copy()

    OUT.parent.mkdir(exist_ok=True)
    nx.write_graphml(g, OUT)
    print(f"Saved {len(g)} points, {g.number_of_edges()} paths to {OUT}")


if __name__ == "__main__":
    main()
