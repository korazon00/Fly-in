
from typing import Optional, Dict, List, Tuple
import heapq
from graph import Graph, Zone
from parser import ParserError


class Dijkstra:
    """Implements Dijkstra's algorithm for finding shortest paths in the graph.

    Uses a priority queue (min-heap) for efficient node selection,
    Also supports multi-path discovery by inflating the secondary
    cost of intermediate zones after each path is found.
    
    Attributes:

    graph: The Graph object to perform pathfinding,
    costs: Dictionary mapping zone name to its best known
    total movement cost from the start zone.
    """
    def __init__(self, graph: Graph) -> None:
        """Initializes the Dijkstra pathfinder with a graph.
        Args:
            graph: The Graph object containing zones and connections
                to perform pathfinding.
        
        Returns:
            A list of zone name strings representing the path from
            start to end, or None if no path exists
        """
        self.graph = graph
        self.costs: Dict[str, float] = {}

    def find_path(self, start: Zone, end: Zone) -> Optional[List[str]]:
        """Finds the shortest path from start to end using Dijkstra's algorithm

        Args:
            start: The Zone to begin pathfinding from.
            end: The Zone to find a path to.
        
        
        """
        for zone_name in self.graph.zones.keys():
            self.costs[zone_name] = float("inf")
        self.costs[start.name] = 0

        came_from: Dict[str, Optional[str]] = {}
        came_from[start.name] = None

        heap: List[Tuple[int, int, str]] = []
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
                                best_zone[neighbor.zone_type.lower().value],
                                neighbor.name)
                                )

        def recreate_path(came_from: Dict[str, Optional[str]],
                          start: Zone,
                          end: Zone) -> Optional[List[str]]:

            """
                Reconstructs the path from end to start using came_from map.
            
            Args:
                came_from: Dictionary mapping each zone name to the
                           name of the zone it was reached from.
                start: The starting zone of the path.
                end: The destination zone of the path.
            
            Returns:
                List of zone name strings from start to end,
                or None if end was never reached.
            """
            if end.name not in came_from:
                return None

            path = []
            current: Optional[str] = end.name
            while current is not None:
                path.append(current)
                current = came_from.get(current)

            path.reverse()

            if path[0] != start.name:
                return None
            return path

        return recreate_path(came_from, start, end)

    def find_paths(self) -> List[List[str]]:
        """
            Discovers multiple distinct paths through the graph.

        Raises:
            ParserError: If start_zone or end_zone is not set on
                the graph, or if no path exists from start to end.
 
        Returns:
            A list of paths, where each path is a list of zone name
            strings from start to end. Contains at least one path.
        """
        paths: List[List[str]] = []

        start = self.graph.start_zone
        end = self.graph.end_zone

        if start is None or end is None:
            raise ParserError("start_zone or end_zone is missing")

        while True:
            path = self.find_path(start, end)

            if not path:
                raise ParserError("no path from start_zone to end_zone")

            if path in paths:
                break

            self.graph.new_cost(path)
            paths.append(path)

        return paths
