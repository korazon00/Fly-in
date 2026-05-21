
try:
    from typing import List
    from graph import Zone, Graph, ZoneType, Connection
    from webcolors import name_to_hex
    from rich import print
except ImportError:
    print("Missing dependency")
    print("Install it with: make install")
    exit(1)


class Drone:
    """
    Represents a single drone navigating through the zone network.

    Each drone follows a pre-assigned path and tracks its current
    position along that path. The drone can be in one of three states:
    moving normally, in transit through a connection toward a restricted
    zone (takes 2 turns), or finished (reached the end zone).

    Attributes:
        id: Unique integer identifier for this drone.
        path: List of Zone objects from start to end.
        position: Current index into the path list.
        is_finish: True if the drone has reached the end zone.
        in_conn: True if the drone is mid-transit toward a
            restricted zone.
    """
    def __init__(self, id: int, path: List) -> None:
        """
        Initializes a Drone with an ID and assigned path.

        Args:
            id: Unique integer identifier for the drone.
            path: List of Zone objects the drone will follow,
                starting at the start zone and ending at the end zone.
        """
        self.id: int = id
        self.path: List[Zone] = path
        self.position: int = 0
        self.is_finish: bool = False
        self.in_conn: bool = False

    def current_zone(self) -> Zone:
        """
        Returns the zone the drone currently occupies.

        Returns:
            The Zone object at the drone's current path position
        """
        return self.path[self.position]

    def next_z_zone(self) -> Zone | None:
        """Returns the next zone in the drone's path.

        Returns:
            The Zone object at position + 1 in the path,
            or None if the drone is already at the last zone.
        """
        if self.position + 1 >= len(self.path):
            return None
        return self.path[self.position + 1]


class Simulation:
    """
    Manages the turn-by-turn simulation of all drones.

    Assigns paths to drones, processes movement each turn while
    respecting zone and connection capacity constraints, handles
    restricted zone 2-turn transit, and outputs colored movement logs.
    Drones are distributed across available paths using round-robin

    assignment (drone i gets path i % len(paths)).

    Attributes:
        graph: The Graph object containing the zone network.
        turns: Current simulation turn counter.
        paths: List of available paths.
        drones: List of all Drone objects in the simulation.
    """
    def __init__(self, graph: Graph, paths: List[List[Zone]]) -> None:
        """
        Initializes the simulation and assigns paths to drones.
        Args:
            graph: The fully constructed Graph object.
            paths: List of paths
        """
        self.graph: Graph = graph
        self.turns: int = 0
        self.paths: List[List[Zone]] = paths
        self.drones: List[Drone] = []

        for i in range(self.graph.nb_drones):
            path = self.paths[i % len(self.paths)]
            drone = Drone(i + 1, path)
            self.drones.append(drone)

    def move(self) -> List[Drone]:
        """
        Processes one simulation turn and moves all eligible drones.

        For each active drone, checks capacity constraints and moves
        the drone if possible. Handles two cases:
        Normal move: drone moves one step forward if the next zone
        and connection are not full.
        Restricted zone transit: takes 2 turns. On turn 1 (in_conn=False),
        the drone enters the connection. On turn 2 (in_conn=True),
        the drone arrives at the restricted zone..

        Returns:
            List of Drone objects that successfully moved this turn.
            Drones that waited are not included.
        """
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
        """
        Initiates the first turn of a 2-turn restricted zone transit.

        Called when a drone starts moving toward a restricted zone.

        Args:
            curr: The zone the drone is currently leaving.
            next_z: The restricted zone the drone is moving toward.
            conn: The connection being traversed.
        """
        curr.current_drones -= 1
        next_z.current_drones += 1
        conn.current_usage += 1

    def print_rainbow(self, name: str) -> str:
        """
        Formats a zone name with cycling rainbow colors using rich markup.

        Each character in the name is wrapped in a different color tag.
        Args:
            name: The zone name string to colorize.

        Returns:

            A string with rich color markup tags applied to each
            character.
        """
        colors = ["red", "yellow", "green", "cyan", "blue", "magenta"]
        rainbow = ""
        for i, char in enumerate(name):
            rainbow += (f"[{colors[i % len(colors)]}]"
                        f"{char}[/{colors[i % len(colors)]}]")
        return rainbow

    def print_color(self, zone: Zone) -> str:
        """
        Formats a zone name with its assigned color using rich markup.
        Handles three cases: no color (defaults to white), rainbow
        color (delegates to print_rainbow), or a named color
        (converted to hex for rich markup compatibility).

        Args:
            zone: The Zone whose name should be colorized.

        Returns:

            A string containing the zone name wrapped in rich color
            markup tags, ready for terminal output via rich.print.

        """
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
        """
        Prints the movement log for all drones that moved this turn.

        Outputs a turn header followed by each moved drone's current
        position. Drones in transit toward a restricted zone show both
        their current zone and destination zone separated by a dash.

        Args:
            moved_drones: List of Drone objects that moved this turn.
            Drones that waited are excluded from output.
        """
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
        """
        Runs the full simulation until all drones reach the end zone.

        Repeatedly calls move() and prints movement output each turn.
        Stops when all drones have is_finish set to True.
        """
        while not all(d.is_finish for d in self.drones):
            moved_drones = self.move()
            self.print_drones_movment(moved_drones)
