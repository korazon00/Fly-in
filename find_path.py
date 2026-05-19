
from typing import Optional, Dict, List, Tuple
import heapq
from graph import Graph, Zone
from parser import ParserError


class Dijkstra:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.costs: Dict[str, int] = {}

    def find_path(self, start: Zone, end: Zone) -> Optional[List[Zone]]:

        for zone_name in self.graph.zones.keys():
            self.costs[zone_name] = float("inf")
        self.costs[start.name] = 0

        came_from: Dict[str, Optional[str]] = {}
        came_from[start.name] = None

        heap: List[Tuple[int, str]] = []
        heapq.heappush(heap, (0, 0, start.name))

        visited: set[str] = set()

        best_zone = {
            "normal": 1,
            "priority": 0,
            "blocked": 9,
            "restricted": 2
        }

        while heap:
            cur_cost, _, cur_name = heapq.heappop(heap)
            cur_zone = self.graph.zones[cur_name]

            if cur_name in visited:
                continue
            visited.add(cur_name)

            if cur_zone == end:
                break
            neighbors = self.graph.get_neighbors(cur_zone)
            for neighbor in neighbors:
                new_cost = cur_cost + neighbor.movement_cost()
                if new_cost < self.costs[neighbor.name]:
                    self.costs[neighbor.name] = new_cost
                    came_from[neighbor.name] = cur_name
                    heapq.heappush(
                            heap,
                            (new_cost,
                                best_zone[neighbor.zone_type.value.lower()],
                                neighbor.name)
                                )

        def recreate_path(came_from: Dict[str, Optional[str]],
                          start: Zone,
                          end: Zone) -> Optional[List[Zone]]:

            if end.name not in came_from:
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

    def find_paths(self) -> List[List[str]]:
        paths: List[List[str]] = []

        while True:
            path = self.find_path(self.graph.start_zone, self.graph.end_zone)
            if not path:
                raise ParserError("no path from start_zone to end_zone")
            if path in paths:
                break
            self.graph.new_cost(path)
            paths.append(path)

        return paths
