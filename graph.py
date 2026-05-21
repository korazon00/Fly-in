
from enum import Enum
from typing import Optional, Dict, List, Any


class ZoneType(Enum):
    """
    Enumeration of possible zone types in the drone network.
 
    Attributes:
        NORMAL: Standard zone, costs 1 turn to enter.
        BLOCKED: Inaccessible zone, drones cannot enter.
        RESTRICTED: Sensitive zone, costs 2 turns to enter.
        PRIORITY: Preferred zone, costs 1 turn but prioritized.
    """
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone:
    """
    Represents a single zone (node) in the drone network graph.
     
    Attributes:
        name: Unique identifier for the zone.
        x: X coordinate of the zone on the map.
        y: Y coordinate of the zone on the map.
        zone_type: The type of zone (normal, blocked, restricted, priority).
        max_drones: Maximum number of drones allowed simultaneously.
        color: Optional display color for visual output.
        current_drones: Current number of drones occupying this zone.
        sec_cost: Secondary cost added during multi-path.
    """
    def __init__(
        self,
        name: str,
        x: int,
        y: int,
        zone_type: ZoneType,
        max_drones: int,
        color: Optional[str] = None
    ) -> None:
        """
        Initializes a Zone with its properties.
 
        Args:
            name: Unique name of the zone. Cannot contain dashes or spaces.
            x: Integer X coordinate on the map.
            y: Integer Y coordinate on the map.
            zone_type: The ZoneType enum value for this zone.
            max_drones: Maximum number of drones allowed at once.
            color: Optional color name for terminal display.
        """
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.max_drones = max_drones
        self.color = color
        self.current_drones: int = 0
        self.sec_cost: int = 0

    def is_blocked(self) -> bool:
        """
        Checks if this zone is blocked and inaccessible to drones.
 
        Returns:
            True if the zone type is BLOCKED, False otherwise.
        """
        return self.zone_type == ZoneType.BLOCKED

    def is_full(self) -> bool:
        """
        Checks if this zone has reached its maximum drone capacity.
 
        Returns:
            True if current_drones >= max_drones, False otherwise.
        """
        return self.current_drones >= self.max_drones

    def movement_cost(self) -> int:
        """
        Calculates the total movement cost to enter this zone.

        Returns:
            Total integer cost in simulation turns to enter this zone.
        """
        if self.zone_type == ZoneType.RESTRICTED:
            base_cost = 2
        else:
            base_cost = 1
        return base_cost + self.sec_cost


class Connection:
    """
    Represents a bidirectional connection between two zones.

    Attributes:
        zone_a: One end of the connection.
        zone_b: The other end of the connection.
        max_link_capacity: Maximum drones allowed on this
            connection simultaneously.
        current_usage: Current number of drones traversing
            this connection this turn.
    """
    def __init__(
        self,
        zone_a: Zone,
        zone_b: Zone,
        max_link_capacity: int = 1
    ) -> None:
        """
        Initializes a Connection between two zones.
 
        Args:
            zone_a: The first zone of the connection.
            zone_b: The second zone of the connection.
            max_link_capacity: Maximum simultaneous drones allowed.
                Defaults to 1.
        """
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity
        self.current_usage: int = 0

    def is_full(self) -> bool:
        """
        Checks if this connection has reached its capacity limit.
 
        Returns:
            True if current_usage >= max_link_capacity, False otherwise.
        """
        return self.current_usage >= self.max_link_capacity

    def get_other_zone(self, zone: Zone) -> Zone:
        """
        Returns the zone on the opposite end of this connection.
 
        Args:
            zone: One of the two zones in this connection.
 
        Returns:
            The other zone in this connection.
        """
        if zone == self.zone_a:
            return self.zone_b
        return self.zone_a


class Graph:
    """
    Represents the full drone network as a graph of zones and connections.
 
    The graph uses an adjacency list for efficient neighbor lookups.
    It tracks all zones, connections, start/end zones, and drone count.
 
    Attributes:
        zones: Dictionary mapping zone name to Zone object.
        connections: List of all Connection objects in the graph.
        start_zone: The starting zone where all drones begin.
        end_zone: The destination zone all drones must reach.
        nb_drones: Total number of drones in the simulation.
        adjacency: Dictionary mapping zone name to its list of
            connected Connection objects for fast neighbor lookup.
    """
    def __init__(self) -> None:
        """Initializes an empty Graph with no zones or connections."""
        self.zones: Dict[str, Zone] = {}
        self.connections: List[Connection] = []
        self.start_zone: Optional[Zone] = None
        self.end_zone: Optional[Zone] = None
        self.nb_drones: int = 0
        self.adjacency: Dict[str, List[Connection]] = {}

    def add_zone(self, zone: Zone) -> None:
        """
        Adds a zone to the graph and initializes its adjacency entry.
 
        Args:
            zone: The Zone object to add to the graph.
        """
        self.zones[zone.name] = zone
        self.adjacency[zone.name] = []

    def add_connection(self, connection: Connection) -> None:
        """
        Adds a bidirectional connection between two zones.

        Args:
            connection: The Connection object to add to the graph.
        """
        self.connections.append(connection)
        self.adjacency[connection.zone_a.name].append(connection)
        self.adjacency[connection.zone_b.name].append(connection)

    def get_neighbors(self, zone: Zone) -> List[Zone]:
        
        """Returns all non-blocked zones directly reachable from a zone.
 
        Args:
            zone: The Zone to find neighbors for.
 
        Returns:
            List of Zone objects reachable from the given zone.
        """
        neighbors = []
        for conn in self.adjacency[zone.name]:
            nbr = conn.get_other_zone(zone)
            if not nbr.is_blocked():
                neighbors.append(nbr)
        return neighbors

    def get_connection(self, a: Zone, b: Zone) -> Optional[Connection]:
        """
        Finds the connection between two specific zones.
 
        Args:
            a: The source zone.
            b: The destination zone.
 
        Returns:
            The Connection object linking zone a and zone b,
            or None if no such connection exists.
        """
        for conn in self.adjacency[a.name]:
            if conn.get_other_zone(a) == b:
                return conn
        return None

    def new_cost(self, path: List[str]) -> None:
        """
        Increases the secondary cost of all zones in a path.

        Start and end zones are excluded from the cost increase
        since all drones must pass through them.
 
        Args:
            path: List of zone names representing the path to penalize.
        """
        if self.start_zone is None or self.end_zone is None:
            return
        for zone in path:
            if zone == self.start_zone.name or zone == self.end_zone.name:
                continue
            self.zones[zone].sec_cost += 10


class Creator:
    """
    Builds a Graph object from parsed map data.

    Attributes:
        data: The raw parsed data dictionary from the Parser.
        graph: The Graph instance being constructed.
    """
    def __init__(self, data: Dict[str, Any]) -> None:
        """Initializes the Creator with parsed map data.
 
        Args:
            data: Dictionary containing parsed map data with keys:
                nb_drones, start, end, zones, and connections.
        """
        self.data: Dict[str, Any] = data
        self.graph: Graph = Graph()
        self.graph.nb_drones = data["nb_drones"]

    def build_graph(self, data: Dict[str, Any]) -> Graph:
        """
        Constructs and returns a fully-built Graph from parsed data.

        Args:
            data: Dictionary containing parsed map data with keys:
                nb_drones, start, end, zones, and connections.
 
        Returns:
            A fully constructed Graph object with all zones,
            connections, start/end references, and drone count set.
        """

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
