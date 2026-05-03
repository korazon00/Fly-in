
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
        came_from[start] = None

        heap: List[Tuple[int, str]] = []
        heapq.heappush(heap, (0, start.name))

        vesited = set()

        while heap:
            cur_cost, cur_name = heapq.heappop(heap)
            cur_zone = self.graph.zones[cur_name]

            if cur_zone in vesited:
                continue
            vesited.add(cur_zone)

            if cur_zone == end:
                break

            for neighbor in self.graph.get_neighbors(cur_zone):
                new_cost = cur_cost + neighbor.movement_cost()
                if new_cost < costs[neighbor.name]:
                    costs[neighbor.name] = new_cost
                    came_from[neighbor] = cur_zone
                    heapq.heappush(heap, (new_cost, neighbor))
        
        def recreate_path(came_from: Dict[str, Optional[str]],
                      start: Zone,
                      end: Zone) -> Optional[List[Zone]]:
        
            if not end.name in came_from:
                return None
            
            path = []
            current = end.name

            while current:
                path.append(current)
                current = came_from.get(current)

            path.reverse()

            if path[0] != start:
                return None

            return path

        return recreate_path(came_from, start, end)
