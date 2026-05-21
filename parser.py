from typing import List, Dict, Any, Tuple
from webcolors import name_to_hex


class ParserError(Exception):
    """
    Raised when the map file contains invalid or unexpected content.
    """
    pass


class Parser:
    """
    Reads a map file line by line, validates each instruction against
    the expected format and constraint rules, and builds a dictionary
    containing all zones, connections, and drone configuration.
 
    The expected file format is:
        nb_drones: <positive_integer>
        start_hub: <name> <x> <y> [metadata]
        end_hub: <name> <x> <y> [metadata]
        hub: <name> <x> <y> [metadata]
        connection: <zone1>-<zone2> [metadata]
 
    Attributes:
        data: Dictionary parsed map data with keys:
            nb_drones, start, end, zones, and connections.
        list_of_con: List of (zone_a, zone_b) tuples tracking
            already-defined connections to detect duplicates.
        coordinates_of_s_and_e: List of (x, y) tuples tracking
            coordinates of start and end zones to ensure uniqueness.
    """
    def __init__(self) -> None:
        """Initializes the Parser with empty data structures."""
        self.data: Dict[str, Any] = {
            "nb_drones": 0,
            "start": None,
            "end": None,
            "zones": {},
            "connections": []
        }
        self.list_of_con: List[Tuple[str, str]] = []
        self.coordinates_of_s_and_e: List[Tuple[int, int]] = []

    def readfile(self, file: str) -> List[str]:
        """
        Reads all lines from a map file.
 
        Args:
            file: Name or path to the map file to read.
 
        Raises:
            ParserError: If the file is not found at the given path.
 
        Returns:
            List of raw strings, one per line including newline characters.
        """
        try:
            with open(file, "r") as f:
                lines = f.readlines()
            return lines
        except FileNotFoundError:
            raise ParserError(f"file not found: {file}")

    def cleanlines(self, lines: List[str]) -> List[str]:
        """
        Strips whitespace, removes empty lines and comments.
 
        Lines starting with '#' are fully removed. Inline comments
        (text after '#' on a non-comment line) are also stripped.
 
        Args:
            lines: Raw list of strings from readfile().
 
        Returns:
            Cleaned list of strings with no empty lines, no comment
            lines, and no inline comment text.
        """
        cleaned = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "#" in line:
                line = line.split("#")[0].strip()
            cleaned.append(line)
        return cleaned

    def parse_nb_drones(self, line: str) -> None:
        """
        Parses and validates the nb_drones definition line.

        Expects the format: 'nb_drones: <positive_integer>'.

        Args:
            line: The first non-empty, non-comment line of the file.

        Raises:
            ParserError: If the line does not start with 'nb_drones',
                if the syntax is invalid, if the value is not an integer,
                or if the value is not greater than 0.
        """
        if not line.lower().startswith("nb_drones"):
            raise ParserError("first line must define 'nb_drones'")

        splt_nb_drones = line.split(":")

        if len(splt_nb_drones) != 2:
            raise ParserError(f"invalid nb_drones syntax in line '{line}'")

        try:
            value = int(splt_nb_drones[1].strip())
        except ValueError:
            raise ParserError("nb_drones must be a positive integer "
                              f"in line: '{line}'")

        if value <= 0:
            raise ParserError(f"nb_drones must be greater than 0 in '{line}'")

        self.data["nb_drones"] = value

    def split_metadata(self,
                       content: str,
                       conn_or_hub: str,
                       line: str) -> tuple[str, Dict[str, str]]:
        """
        Splits a zone or connection definition into main content and metadata.

        Allowed hub metadata keys: color, zone, max_drones.
        Allowed connection metadata key: max_link_capacity.

        Args:
            content: The content string after the instruction prefix,
                e.g. 'roof1 3 4 [zone=restricted color=red]'.
            conn_or_hub: Either 'hub' or 'connection' to determine
                which metadata keys are valid.
            line: The original full line string, used in error messages.

        Raises:
            ParserError: If metadata brackets are malformed, if a metadata
                item is missing '=', if a value is empty, if an unknown
                key is used, or if a key appears more than once.
 
        Returns:
            A tuple of (main_content, metadata_dict) where main_content
            is the string before '[' and metadata_dict maps key strings
            to value strings.
        """
        tags_hub = ('color', 'zone', 'max_drones')
        if "[" not in content:
            return content, {}

        if content.count("[") != 1 or content.count("]") != 1:
            raise ParserError(f"invalid zone syntax in line: ({line})")

        if not content.endswith("]"):
            raise ParserError(f"invalid metadata syntax in line: ({line})")

        main, meta = content.split("[", 1)
        meta = meta[:-1]

        metadata: Dict[str, str] = {}
        for item in meta.split():
            if item.count("=") != 1:
                raise ParserError(f"invalid metadata item: '{item}' "
                                  f"in line: '{line}'")
            key, value = item.split("=")
            if not value:
                raise ParserError("Invalid metadata item '{key}={value}' "
                                  f"in line: '{line}'")
            if conn_or_hub == "hub":
                if key.lower() not in tags_hub:
                    raise ParserError(f"invalid metadata in line: '{line}'")
            elif conn_or_hub == "connection":
                if key.lower() != "max_link_capacity":
                    raise ParserError(f"invalid metadata in line: '{line}'")
            if key.lower() in metadata.keys():
                raise ParserError(f"duplicate metadata item in line: '{line}'")
            metadata[key] = value

        return main.strip(), metadata

    def parse_zone(self, line: str, zone_role: str) -> None:
        """
        Parses and validates a zone definition line.
 
        Handles all three zone roles: 'hub', 'start_hub', and 'end_hub'.
        Validates zone name, coordinates, type, capacity, and color.
        Adds the zone to self.data['zones'] and sets self.data['start']
        or self.data['end'] for the respective roles.
 
        Args:
            line: The full zone definition line, e.g.:
                'hub: roof1 3 4 [zone=restricted color=red]'
            zone_role: One of 'hub', 'start_hub', or 'end_hub'.
 
        Raises:
            ParserError: If any of the following are invalid:
                zone name (contains dash or space), coordinates (not integers),
                duplicate coordinates for start/end zones, unknown zone type,
                invalid max_drones value, invalid color name, duplicate zone
                name, multiple start/end definitions, or blocked start/end zone.
        """

        prefix = f"{zone_role}:"
        content = line[len(prefix):].strip()

        main, meta = self.split_metadata(content, "hub", line)
        parts = main.split()

        if len(parts) != 3:
            raise ParserError("zone must have name and "
                              f"coordinates in line: {line}")

        name = parts[0]

        if "-" in name or " " in name:
            raise ParserError(f"invalid zone name in line: {line}")

        try:
            x = int(parts[1])
            y = int(parts[2])
            if (x, y) in self.coordinates_of_s_and_e:
                raise ParserError("The zones coordinates will always be a "
                                  "unique start and a unique "
                                  f"end zone in line: '{line}'")
            if zone_role in ('start_hub', 'end_hub'):
                self.coordinates_of_s_and_e.append((x, y))
        except ValueError:
            raise ParserError("zone coordinates must be integers "
                              f"in line: '{line}'")

        zone_type = meta.get("zone", "normal").lower()
        if zone_type.lower() not in ("normal",
                                     "blocked", "restricted", "priority"):
            raise ParserError(f"invalid zone type: {zone_type} "
                              f"in line: '{line}'")
        try:
            if zone_role in ('start_hub', 'end_hub'):
                max_drones = self.data["nb_drones"]
            else:
                max_drones = int(meta.get("max_drones", 1))

            if max_drones <= 0:
                raise ParserError("max_drones must be positive and "
                                  f"be greater than 0 in line: '{line}'")
        except ValueError:
            raise ParserError(f"max_drones must be integer in line: '{line}'")

        color = meta.get("color")
        if color and color.lower() != "rainbow":
            try:
                name_to_hex(color)
            except ValueError:
                raise ParserError("the '{color}' is not valid color in "
                                  f"line: '{line}'")
            if " " in color:
                raise ParserError("color name must be a single word "
                                  f"in line: '{line}'")

        zone = {
            "name": name,
            "x": x,
            "y": y,
            "zone": zone_type,
            "color": color,
            "max_drones": max_drones,
        }

        if zone_role == "hub":
            if name in self.data["zones"]:
                raise ParserError(f"duplicate zone: {name} in line: '{line}'")
            self.data["zones"][name] = zone

        elif zone_role == "start_hub":
            if self.data["start"]:
                raise ParserError("multiple start_hub defined "
                                  f"in line: '{line}'")
            if name in self.data["zones"]:
                raise ParserError(f"duplicate zone: {name} in line: '{line}'")
            if zone_type.lower() == "blocked":
                raise ParserError("start_zone doesn't have "
                                  f"to be a blocked zone in line: '{line}'")
            self.data["start"] = zone
            self.data["zones"][name] = zone

        elif zone_role == "end_hub":
            if self.data["end"]:
                raise ParserError("multiple end_hub defined")
            if name in self.data["zones"]:
                raise ParserError(f"duplicate zone: {name} in line: '{line}'")
            if zone_type.lower() == "blocked":
                raise ParserError("fend_zone doesn't have to be a "
                                  f"blocked zone in line: '{line}'")
            self.data["end"] = zone
            self.data["zones"][name] = zone

    def parse_connection(self, line: str) -> None:
        """
        Parses and validates a connection definition line.
 
        Validates that both referenced zones exist, that the connection
        is not a duplicate, that a zone does not connect to itself,
        and that max_link_capacity is valid.
        Appends the connection to self.data['connections'] on success.
 
        Args:
            line: The full connection definition line, e.g.:
                'connection: zoneA-zoneB [max_link_capacity=2]'
 
        Raises:
            ParserError: If the syntax is missing a dash separator,
                if either zone name is undefined, if the connection is
                a duplicate, if source equals destination, or if
                max_link_capacity is not a positive integer.
        """
        content = line[len("connection:"):].strip()
        main, meta = self.split_metadata(content, "connection", line)

        if "-" not in main:
            raise ParserError(f"invalid connection syntax in line: '{line}'")

        a, b = main.split("-", 1)
        if (a, b) in self.list_of_con or (b, a) in self.list_of_con:
            raise ParserError(f"duplicate connection in line: '{line}'")
        elif a == b:
            raise ParserError(f"invalid connection '{a}-{b}': "
                              "source and destination must be "
                              f"different in line: '{line}'")
        else:
            self.list_of_con.append((a, b))

        if a not in self.data["zones"] or b not in self.data["zones"]:
            raise ParserError("connection uses undefined zone "
                              f"in line: '{line}'")

        try:
            max_cap = int(meta.get("max_link_capacity", 1))
        except ValueError:
            raise ParserError("max_link_capacity must be "
                              f"integer in line: '{line}'")
        if max_cap <= 0:
            raise ParserError("max_link_capacity must be "
                              f"positive in line: '{line}'")

        self.data["connections"].append({
            "from": a,
            "to": b,
            "max_link_capacity": max_cap,
        })

    def parse(self, file: str) -> Dict[str, Any]:
        """
        Parses a complete map file and returns structured data.

        Args:
            file: Name or path to the map file to parse.
 
        Raises:
            ParserError: If the file is empty, if nb_drones is duplicated,
                if any line has an unknown instruction,
                if no connections are defined, or if start_hub or
                end_hub is missing.
 
        Returns:
            Dictionary with the following keys:
                nb_drones (int): Number of drones to simulate.
                start (dict): Start zone data dictionary.
                end (dict): End zone data dictionary.
                zones (dict): Mapping of zone name to zone data dict.
                connections (list): List of connection data dicts.
        """
        no_conn_flag = True
        lines = self.cleanlines(self.readfile(file))

        if not lines:
            raise ParserError("empty file")

        self.parse_nb_drones(lines[0])

        for line in lines[1:]:
            if line.startswith("start_hub:"):
                self.parse_zone(line, "start_hub")
            elif line.startswith("end_hub:"):
                self.parse_zone(line, "end_hub")
            elif line.startswith("hub:"):
                self.parse_zone(line, "hub")
            elif line.startswith("connection:"):
                no_conn_flag = False
                self.parse_connection(line)
            elif line.startswith("nb_drones:"):
                raise ParserError(f"duplicate nb drones in '{line}'")
            else:
                raise ParserError(f"unknown instruction: '{line}'")

        if no_conn_flag:
            raise ParserError("connection missing")

        if self.data["start"] is None or self.data["end"] is None:
            raise ParserError("start_hub or end_hub missing")

        return self.data
