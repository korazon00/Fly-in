
from typing import Optional, Dict, List, Any
import heapq
from graph import Graph, Zone


class Dijkstra:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def find_path(self, start, end) -> Optional[List[Zone]]:

        costs: Dict[str, int] = {}
        for zone_name in self.graph.zones.keys():
            costs[zone_name] = float("inf")
        costs[start] = 0

        came_from: Dict[str, Optional[str]] = {}
        came_from[start] = None

        