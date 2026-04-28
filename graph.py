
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

    def is_blocked(self) -> bool:
        return self.zone_type == ZoneType.BLOCKED
    
    def is_full(self) -> bool:
        return self.current_drones >= self.max_drones

    def movement_cost(self) -> int:
        if self.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1
    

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


class Graph:
    def __init__(self) -> None:
        zones: Dict[str, Zone] = {}
        connections: List[Connection] = []
        start_zone: Optional[Zone] = None
        end_zone: Optional[Zone] = None
        nb_drones: int = 0
        
