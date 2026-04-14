from typing import List, Dict
from pydantic import BaseModel, Field, model_validator


class ParserError(Exception):
    pass


class Parser:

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
                if not line:
                    continue
                if line.startswith("#"):
                    continue
                if "#" in line:
                    line = line.split("#")[0].strip()
                cleaned.append(line)
            return cleaned

    def parse_nb_drones(self, line: str) -> int:
        if not line.startswith("nb_drones"):
            raise ParserError("first line must define 'nb_drones'")
        try:
            value = int(line.split(":")[1].strip())
            if value <= 0:
                raise ValueError
            return value
        except ValueError:
            raise ParserError("nb_drones must be positive integer")

    def parser(self, file: str) -> None:
        lines = self.readfile(file)
        lines = self.cleanlines(lines)

        if not lines:
            raise ParserError("empty file")

        nb = self.parse_nb_drones(lines[0])
        print("nb_drones:", nb)
