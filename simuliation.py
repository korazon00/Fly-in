
from typing import List, Dict, Any, Tuple
from graph import Zone, Graph


class Drone:
    def __init__(self, id: int) -> None:
        self.id: int = id
        self.position: int
        self.path: List[Zone]
        self.is_finish: bool = False


class Simulation:
    def __init__(self, graph: Graph) -> None:
        self.graph: Graph = graph
        self.drones: List[Drone]
        self.paths: List[List[Zone]]
        
