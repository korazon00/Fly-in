from typing import List, Dict, Any, Tuple
from webcolors import name_to_hex


class ParserError(Exception):
    pass


class Parser:
    def __init__(self) -> None:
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
        try:
            with open(file, "r") as f:
                lines = f.readlines()
            return lines
        except FileNotFoundError:
            raise ParserError(f"file not found: {file}")

    def cleanlines(self, lines: List[str]) -> List[str]:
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
