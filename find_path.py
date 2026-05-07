
from typing import Optional, Dict, List, Tuple,  Any
import heapq
from graph import Graph, Zone


class Dijkstra:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def find_path(self, start: Zone, end: Zone) -> Optional[List[Zone]]:

        costs: Dict[str, int] = {}
        for zone_name in self.graph.zones.keys():
            costs[zone_name] = float("inf")
        costs[start.name] = 0

        came_from: Dict[str, Optional[str]] = {}
        came_from[start.name] = None

        heap: List[Tuple[int, str]] = []
        heapq.heappush(heap, (0, start.name))

        visited: set[str] = set()

        while heap:
            cur_cost, cur_name = heapq.heappop(heap)
            cur_zone = self.graph.zones[cur_name]

            if cur_name in visited:
                continue
            visited.add(cur_name)

            if cur_zone == end:
                break
            neighbors = self.graph.get_neighbors(cur_zone)
            for neighbor in neighbors:
                new_cost = cur_cost + neighbor.movement_cost()
                if new_cost < costs[neighbor.name]:
                    costs[neighbor.name] = new_cost
                    came_from[neighbor.name] = cur_name
                    heapq.heappush(heap, (new_cost, neighbor.name))
        
        def recreate_path(came_from: Dict[str, Optional[str]],
                      start: Zone,
                      end: Zone) -> Optional[List[Zone]]:

            if not end.name in came_from:
                return None

            path = []
            current = end.name
            while current is not None:
                path.append(current)
                current = came_from.get(current)

            path.reverse()

            if path[0] != start.name:
                return None

            return path

        return recreate_path(came_from, start, end)
