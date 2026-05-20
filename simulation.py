
from typing import List
from graph import Zone, Graph, ZoneType, Connection

try:
    from webcolors import name_to_hex
    from rich import print
except ImportError:
    print("Missing dependency")
    print("Install it with: make install")
    exit(1)


class Drone:
    def __init__(self, id: int, path: List) -> None:
        self.id: int = id
        self.path: List[Zone] = path
        self.position: int = 0
        self.is_finish: bool = False
        self.in_conn: bool = False

    def current_zone(self) -> Zone:
        return self.path[self.position]

    def next_z_zone(self) -> Zone | None:
        if self.position + 1 >= len(self.path):
            return None
        return self.path[self.position + 1]


class Simulation:
    def __init__(self, graph: Graph, paths: List[List[Zone]]) -> None:
        self.graph: Graph = graph
        self.turns: int = 0
        self.paths: List[List[Zone]] = paths
        self.drones: List[Drone] = []

        for i in range(self.graph.nb_drones):
            path = self.paths[i % len(self.paths)]
            drone = Drone(i + 1, path)
            self.drones.append(drone)

    def move(self) -> List[Drone]:
        moved_drones: List[Drone] = []
        self.turns += 1

        for drone in self.drones:
            if drone.is_finish:
                continue

            curr = drone.current_zone()
            next_z = drone.next_z_zone()

            if next_z is None:
                drone.is_finish = True
                continue

            conn = self.graph.get_connection(curr, next_z)
            if conn is None:
                continue

            if (conn.is_full() or next_z.is_full()) and not drone.in_conn:
                continue

            if next_z.zone_type.value == ZoneType.RESTRICTED.value:
                if not drone.in_conn:
                    self.restricted_moves(curr, next_z, conn)
                    drone.in_conn = True
                    moved_drones.append(drone)
                    continue

                else:
                    conn.current_usage -= 1
                    drone.position += 1
                    drone.in_conn = False
                    if next_z == self.graph.end_zone:
                        drone.is_finish = True
                    moved_drones.append(drone)
                    continue

            curr.current_drones -= 1
            next_z.current_drones += 1

            conn.current_usage += 1
            drone.position += 1
            moved_drones.append(drone)

            if next_z == self.graph.end_zone:
                drone.is_finish = True

        for conn in self.graph.connections:
            conn.current_usage = 0

        return moved_drones

    def restricted_moves(self, curr: Zone,
                         next_z: Zone,
                         conn: Connection) -> None:
        curr.current_drones -= 1
        next_z.current_drones += 1
        conn.current_usage += 1

    def print_rainbow(self, name: str) -> str:
        colors = ["red", "yellow", "green", "cyan", "blue", "magenta"]
        rainbow = ""
        for i, char in enumerate(name):
            rainbow += (f"[{colors[i % len(colors)]}]"
                        f"{char}[/{colors[i % len(colors)]}]")
        return rainbow

    def print_color(self, zone: Zone) -> str:
        name_zone = zone.name
        if not zone.color:
            color = "white"
        elif zone.color.lower() == "rainbow":
            name_zone = self.print_rainbow(zone.name)
        else:
            color = name_to_hex(zone.color)
            name_zone = f"[{color}]{zone.name}[/{color}]"
        return name_zone

    def print_drones_movment(self, moved_drones: List[Drone]) -> None:
        print(f"turn: {self.turns}")
        for drone in moved_drones:
            curr = drone.current_zone()
            next_z_zone = drone.next_z_zone()
            if drone:
                name_of_zone = self.print_color(curr)
            if next_z_zone:
                name_of_next_z = self.print_color(next_z_zone)

            if drone.current_zone():
                if drone.in_conn:
                    print(f"D{drone.id}-{name_of_zone}-"
                          f"{name_of_next_z}", end=" ")
                else:
                    print(f"D{drone.id}-{name_of_zone}", end=" ")
        print()
        print()

    def run(self) -> None:
        while not all(d.is_finish for d in self.drones):
            moved_drones = self.move()
            self.print_drones_movment(moved_drones)
