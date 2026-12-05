"""The live people count from the Mac, and the crowd level it gives the main path."""
import time

import networkx as nx

from app.graph import nearest_node
from app.places import MRT, VENUE

STALE_SECONDS = 120  # no update for 2 minutes -> "stale"


class CrowdState:
    """Keeps only the latest count and when it arrived. Nothing else."""

    def __init__(self, packed_count):
        self.packed_count = packed_count
        self.count = None        # None = no reading yet
        self.updated_at = None   # time.time() of the last reading

    def update(self, count):
        self.count = count
        self.updated_at = time.time()

    def age_seconds(self):
        if self.updated_at is None:
            return None
        return time.time() - self.updated_at

    def is_stale(self):
        age = self.age_seconds()
        return age is None or age > STALE_SECONDS

    def level(self):
        """0 = empty, 1 = packed."""
        if self.count is None:
            return 0.0
        return min(1.0, self.count / self.packed_count)

    def summary(self):
        age = self.age_seconds()
        return {
            "people": self.count,
            "level": round(self.level(), 2),
            "packed_count": self.packed_count,
            "stale": self.is_stale(),
            "age_seconds": None if age is None else round(age),
        }


def edge_key(u, v):
    """The same key for a path piece in both directions."""
    return (u, v) if u < v else (v, u)


def main_route(g):
    """The shortest walk venue -> MRT (by metres): the path everyone takes."""
    start, end = nearest_node(g, *VENUE), nearest_node(g, *MRT)
    nodes = nx.shortest_path(g, start, end, weight="length")
    edges = {edge_key(a, b) for a, b in zip(nodes, nodes[1:])}
    return start, end, edges


def edge_crowd(main_edges, level):
    """Crowd level of each path piece: the live level on the main route, 0 elsewhere."""
    return {key: level for key in main_edges}
