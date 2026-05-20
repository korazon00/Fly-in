
from enum import Enum
from typing import Optional, Dict, List, Any


class ZoneType(Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone:
    def __init__(
        self,
        name: str,
        x: int,
        y: int,
        zone_type: ZoneType,
        max_drones: int,
        color: Optional[str] = None
    ) -> None:
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.max_drones = max_drones
        self.color = color
        self.current_drones: int = 0
        self.sec_cost: int = 0
        self.reserved: int = 0

    def is_blocked(self) -> bool:
        return self.zone_type == ZoneType.BLOCKED

    def is_full(self) -> bool:
        return self.current_drones >= self.max_drones

    def movement_cost(self) -> int:
        if self.zone_type == ZoneType.RESTRICTED:
            base_cost = 2
        else:
            base_cost = 1
        return base_cost + self.sec_cost


class Connection:
    def __init__(
        self,
        zone_a: Zone,
        zone_b: Zone,
        max_link_capacity: int = 1
    ) -> None:
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity
        self.current_usage: int = 0

    def is_full(self) -> bool:
        return self.current_usage >= self.max_link_capacity

    def get_other_zone(self, zone: Zone) -> Zone:
        if zone == self.zone_a:
            return self.zone_b
        return self.zone_a


class Graph:
    def __init__(self) -> None:
        self.zones: Dict[str, Zone] = {}
        self.connections: List[Connection] = []
        self.start_zone: Optional[Zone] = None
        self.end_zone: Optional[Zone] = None
        self.nb_drones: int = 0
        self.adjacency: Dict[str, List[Connection]] = {}

    def add_zone(self, zone: Zone) -> None:
        self.zones[zone.name] = zone
        self.adjacency[zone.name] = []

    def add_connection(self, connection: Connection) -> None:
        self.connections.append(connection)
        self.adjacency[connection.zone_a.name].append(connection)
        self.adjacency[connection.zone_b.name].append(connection)

    def get_neighbors(self, zone: Zone) -> List[Zone]:
        neighbors = []
        for conn in self.adjacency[zone.name]:
            nbr = conn.get_other_zone(zone)
            if not nbr.is_blocked():
                neighbors.append(nbr)
        return neighbors

    def get_connection(self, a: Zone, b: Zone) -> Optional[Connection]:
        for conn in self.adjacency[a.name]:
            if conn.get_other_zone(a) == b:
                return conn
        return None

    def new_cost(self, path: List[str]) -> None:
        if self.start_zone is None or self.end_zone is None:
            return
        for zone in path:
            if zone == self.start_zone.name or zone == self.end_zone.name:
                continue
            self.zones[zone].sec_cost += 10


class Creator:
    def __init__(self, data: Dict[str, Any]) -> None:
        self.data: Dict[str, Any] = data
        self.graph: Graph = Graph()
        self.graph.nb_drones = data["nb_drones"]

    def build_graph(self, data: Dict[str, Any]) -> Graph:

        for _, zone_data in data["zones"].items():
            zone = Zone(
                name=zone_data["name"],
                x=zone_data["x"],
                y=zone_data["y"],
                zone_type=ZoneType(zone_data["zone"].lower()),
                max_drones=zone_data["max_drones"],
                color=zone_data["color"]
                )
            self.graph.add_zone(zone)

        self.graph.start_zone = self.graph.zones[data["start"]["name"]]
        self.graph.end_zone = self.graph.zones[data["end"]["name"]]

        for conn_data in data["connections"]:
            zone_a = self.graph.zones[conn_data["from"]]
            zone_b = self.graph.zones[conn_data["to"]]
            connection = Connection(
                zone_a=zone_a,
                zone_b=zone_b,
                max_link_capacity=conn_data["max_link_capacity"]
            )
            self.graph.add_connection(connection)

        return self.graph
