
from typing import List, Dict, Any, Tuple
from graph import Zone, Graph, ZoneType
# from rich import print


class Drone:
    def __init__(self, id: int, path: List) -> None:
        self.id: int = id
        self.path: List = path
        self.position: int = 0
        self.is_finish: bool = False
        self.in_conn: bool = False
        self.in_res_zone: bool = False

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


    def move(self) -> bool:
        moved = False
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

            if drone.in_res_zone:
                curr.max_drones -= 1
                drone.in_res_zone = False

            #chorot bash n7arak drone
            if (conn.is_full() or next.is_full()) and not drone.in_conn:
                continue

            #waaa ila kant restricted chno ndiro
            if next.zone_type.value == ZoneType.RESTRICTED.value:
                if not drone.in_conn:
                    self.restricted_moves(curr, next, conn)
                    drone.in_conn = True

                else:
                    conn.current_usage -= 1
                    drone.position += 1
                    drone.in_conn = False
                    next.max_drones += 1
                    drone.in_res_zone = True
                    if next == self.graph.end_zone:
                        drone.is_finish = True
                moved = True
                continue

            #ta7arokat w dakchi
            curr.current_drones -= 1
            next.current_drones += 1

            conn.current_usage += 1
            drone.position += 1
            moved = True

            #wach drone wslat
            if next == self.graph.end_zone:
                drone.is_finish = True

        for conn in self.graph.connections:
            conn.current_usage = 0

        return moved
    
    def restricted_moves(self, curr, next, conn) -> None:
        curr.current_drones -= 1
        next.current_drones += 1
        conn.current_usage += 1

    def print_drones_movment(self) -> None:
        print(f"turn: {self.turns}")
        for drone in self.drones:
            if drone.current_zone():
                if drone.in_conn:
                    print(f"D{drone.id}-{drone.current_zone()}-{drone.next_zone()}")
                else:
                    print(f"D{drone.id}-{drone.current_zone().name}")

    def run(self):
        while not all(d.is_finish for d in self.drones):
            moved = self.move()
            self.print_drones_movment()
            print()
            if not moved:
                print("Error: deadlock detected!")
                break

