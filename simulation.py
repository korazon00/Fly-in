
from typing import List, Dict, Any, Tuple
from graph import Zone, Graph, ZoneType
from webcolors import name_to_hex
from rich import print


class Drone:
    def __init__(self, id: int, path: List) -> None:
        self.id: int = id
        self.path: List = path
        self.position: int = 0
        self.is_finish: bool = False
        self.in_conn: bool = False

    def current_zone(self) -> Zone:
        return self.path[self.position]

    def next_zone(self) -> Zone | None:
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
            next = drone.next_zone()

            if next is None:
                drone.is_finish = True
                continue

            conn = self.graph.get_connection(curr, next)
            if conn is None:
                continue

            #chorot bash n7arak drone
            if (conn.is_full() or next.is_full()) and not drone.in_conn:
                continue

            #waaa ila kant restricted chno ndiro
            if next.zone_type.value == ZoneType.RESTRICTED.value:
                if not drone.in_conn:
                    self.restricted_moves(curr, next, conn)
                    drone.in_conn = True
                    moved_drones.append(drone)
                    continue

                else:
                    conn.current_usage -= 1
                    drone.position += 1
                    drone.in_conn = False
                    if next == self.graph.end_zone:
                        drone.is_finish = True
                    moved_drones.append(drone)
                    continue

            #ta7arokat w dakchi
            curr.current_drones -= 1
            next.current_drones += 1

            conn.current_usage += 1
            drone.position += 1
            moved_drones.append(drone)

            #wach drone wslat
            if next == self.graph.end_zone:
                drone.is_finish = True
    
        for conn in self.graph.connections:
            conn.current_usage = 0

        return moved_drones
    
    def restricted_moves(self, curr, next, conn) -> None:
        curr.current_drones -= 1
        next.current_drones += 1
        conn.current_usage += 1

    def print_rainbow(self, name: str) -> str:
        colors = ["red", "yellow", "green", "cyan", "blue", "magenta"]
        rainbow = ""
        for i, char in enumerate(name):
            rainbow += f"[{colors[i % len(colors)]}]{char}[/{colors[i % len(colors)]}]"
        return rainbow
    
    def print_color(self, drone: Drone) -> str:
        name_drone = drone.name
        if not drone.color:
            color = "white"
        elif drone.color.lower() == "rainbow":
            name_drone = self.print_rainbow(drone.name)
        else:
            color = name_to_hex(drone.color)
            name_drone = f"[{color}]{drone.name}[/{color}]"
        return name_drone

    def print_drones_movment(self, moved_drones) -> None:
        print(f"turn: {self.turns}")
        for drone in moved_drones:
            curr = drone.current_zone()
            next_zone = drone.next_zone()
            if drone:
                name_of_drone = self.print_color(curr)
            if next_zone:
                name_of_next = self.print_color(next_zone)



            # if not curr.color:
            #     color = "white"
            # elif curr.color.lower() == "rainbow":
            #     color = self.print_rainbow(curr.name)
            #     print("rainbow:::::", color, ";;;;;")
            # else:
            #     color = name_to_hex(curr.color)
            # if next_zone:
            #     if not next_zone.color or next_zone.color.lower() == "rainbow":
            #         n_color = "white"
            #     else:
            #         n_color = name_to_hex(next_zone.color)
            if drone.current_zone():
                if drone.in_conn:
                    print(f"D{drone.id}-{name_of_drone}-{name_of_next}", end=" ")
                else:
                    print(f"D{drone.id}-{name_of_drone}", end=" ")
        print()
        print()

    def run(self):
        while not all(d.is_finish for d in self.drones):
            moved_drones = self.move()
            self.print_drones_movment(moved_drones)

