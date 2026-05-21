*This project has been created as part of the 42 curriculum by \<faeljedd\>.*

---

# Fly-in

> Design an efficient drone routing system that navigates multiple drones through connected zones while minimizing simulation turns and handling movement constraints.

---

## Description

**Fly-in** is a drone routing simulation system written in Python. The goal is to move a fleet of drones from a central starting zone to a target destination zone, navigating through a network of connected zones in the **fewest possible simulation turns**.

The program reads a map file describing the zone network, finds optimal paths using a custom implementation of **Dijkstra's algorithm**, and runs a turn-by-turn simulation that respects all movement and capacity constraints.

### Key Features

- Custom graph implementation (no external graph libraries)
- Dijkstra's pathfinding with zone-type prioritization
- Multi-path discovery to distribute drones across different routes
- Full zone and connection capacity enforcement
- Restricted zone 2-turn transit handling
- Colored terminal output with `rich` for visual feedback
- Rainbow color effect for zones with `color=rainbow`
- Strict map file parser with descriptive error messages

---

## Instructions

### Requirements

- Python 3.10 or later
- [`uv`](https://github.com/astral-sh/uv) package manager

### Installation

Install all dependencies:

```bash
make install
```

### Running the Simulation

```bash
make run
```

Or directly with a custom map file:

```bash
uv run python3 main.py <map_file>
```

**Example:**

```bash
uv run python3 main.py maps/easy/01_linear_path.txt
```

### Other Commands

| Command | Description |
|---------|-------------|
| `make install` | Install project dependencies via `uv` |
| `make run` | Run the simulation with `file.txt` |
| `make debug` | Run in debug mode using `pdb` |
| `make lint` | Run `flake8` and `mypy` checks |
| `make clean` | Remove `__pycache__` and `.mypy_cache` |

---

## Map File Format

Map files follow a strict format. Here is a complete example:

```
nb_drones: 5

start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: roof2 6 2 [zone=normal color=blue]
hub: corridorA 4 3 [zone=priority color=green max_drones=2]
hub: tunnelB 7 4 [zone=normal color=red]
hub: obstacleX 5 5 [zone=blocked color=gray]

connection: hub-roof1
connection: hub-corridorA
connection: roof1-roof2
connection: roof2-goal
connection: corridorA-tunnelB [max_link_capacity=2]
connection: tunnelB-goal
```

### Zone Types

| Type | Movement Cost | Behavior |
|------|--------------|----------|
| `normal` | 1 turn | Standard movement |
| `priority` | 1 turn | Preferred by pathfinding over normal zones |
| `restricted` | 2 turns | Takes 2 simulation turns to enter |
| `blocked` | ∞ | Inaccessible — drones cannot enter |

### Rules

- Zone names cannot contain dashes `-` or spaces
- `max_drones` (default: 1) — maximum drones in a zone simultaneously
- `max_link_capacity` (default: 1) — maximum drones traversing a connection simultaneously
- Start and end zones accept all drones simultaneously
- Comments start with `#` and are ignored

---

## Example Input and Output

**Map file (`easy.txt`):**
```
nb_drones: 2

start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```

**Expected output:**
```
turn: 1
D1-waypoint1 

turn: 2
D1-waypoint2 D2-waypoint1 

turn: 3
D1-goal D2-waypoint2 

turn: 4
D2-goal
```

## Algorithm Explanation

### Pathfinding: Dijkstra with Priority Scoring

The pathfinding is implemented from scratch using **Dijkstra's algorithm** with a min-heap (priority queue) for efficiency.

Each node in the heap is a tuple:
```
(primary_cost, priority_score, zone_name)
```

- `primary_cost` — total movement cost in turns (restricted = 2, others = 1)
- `priority_score` — tiebreaker that favors priority zones (0) over normal zones (1)

This ensures that when two paths have equal turn cost, the one passing through `priority` zones is always chosen, satisfying the spec requirement:
> *"priority zones should be prioritized in pathfinding"*

**Complexity:** `O((V + E) log V)` where V = number of zones, E = number of connections.

### Multi-Path Discovery

To distribute drones across multiple routes, the algorithm runs Dijkstra in a loop:

1. Find the shortest path
2. Inflate the secondary cost (`sec_cost += 10`) of all intermediate zones on that path
3. Run Dijkstra again — the inflated costs push it toward alternative routes
4. Stop when Dijkstra returns a path already seen (no new routes available)

This produces a list of distinct paths. Drones are then assigned to paths in **round-robin order** (`drone i → path i % len(paths)`), spreading traffic evenly.

### Simulation Engine

The simulation runs in **discrete turns**. Each turn:

1. Every active drone checks if it can move to its next zone
2. A drone waits if its target zone or connection is at full capacity
3. Movement updates zone and connection occupancy immediately, allowing following drones to benefit from freed capacity in the same turn

**Restricted zone handling (2-turn transit):**
- Turn 1: Drone enters the connection (`in_conn = True`), leaves current zone
- Turn 2: Drone arrives at the restricted zone (`in_conn = False`)
- The drone **must** complete transit — it cannot wait on the connection

**Deadlock detection:** If no drone moves for an entire turn while drones remain undelivered, the simulation stops and reports a deadlock error.

### Design Decisions

| Decision | Reason |
|----------|--------|
| No `networkx` or graph libraries | Required by project constraints |
| Adjacency list over adjacency matrix | O(degree) neighbor lookup vs O(V); efficient for sparse graphs |
| Tuple cost `(primary, priority_score)` | Tiebreaks in favor of priority zones without changing actual turn count |
| `sec_cost` inflation for multi-path | Simple and effective way to find alternative routes without modifying the graph structure |
| Round-robin path assignment | Evenly distributes drones without complex scheduling |
| Object-oriented throughout | Required by project constraints; also makes state management clean |

---

## Visual Representation

The simulation uses the [`rich`](https://github.com/Textualize/rich) library for colored terminal output, making it easy to follow drone movements visually.

### Color Support

Each zone can be assigned a color in the map file using `color=<name>`. When a drone occupies that zone, its name is rendered in that color in the terminal output.

**Supported values:** any valid CSS color name (e.g. `red`, `blue`, `cyan`, `magenta`, `gray`) validated via the `webcolors` library.

**Special value — `rainbow`:** Each character of the zone name is rendered in a different cycling color (red → yellow → green → cyan → blue → magenta), producing a rainbow effect.

### In-Transit Display

When a drone is mid-transit toward a restricted zone (turn 1 of 2), the output shows both the current zone and destination:

```
D3-[red]roof1[/red]-[blue]restricted_zone[/blue]
```

This makes it immediately clear which drones are still in flight versus which have arrived.

### How It Enhances User Experience

- **Colors** make it easy to distinguish zones at a glance
- **Turn headers** (`turn: N`) clearly separate each simulation step
- **In-transit display** shows exactly where each drone is between zones
- **Deadlock error message** immediately signals routing problems
- **Rainbow zones** provide a fun visual cue for special zones

---

## Project Structure

```
.
├── main.py          # Entry point — orchestrates the full pipeline
├── parser.py        # Map file parser with full validation
├── graph.py         # Zone, Connection, Graph, and Creator classes
├── find_path.py     # Dijkstra pathfinding and multi-path discovery
├── simulation.py    # Drone class and turn-by-turn simulation engine
├── Makefile         # Automation for install, run, lint, debug, clean
├── pyproject.toml   # Project dependencies
└── README.md        # This file
```

---

## Resources

### Algorithms and Graph Theory
- [Dijkstra's Algorithm — Wikipedia](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [Priority Queue / heapq — Python Docs](https://docs.python.org/3/library/heapq.html)
- [Introduction to Graph Theory — Khan Academy](https://www.khanacademy.org/computing/computer-science/algorithms/graph-representation/a/describing-graphs)
- [Pathfinding Algorithms Visualized](https://www.redblobgames.com/pathfinding/a-star/introduction.html)

### Python References
- [Python Type Hints — mypy docs](https://mypy.readthedocs.io/en/stable/)
- [PEP 257 — Docstring Conventions](https://peps.python.org/pep-0257/)
- [flake8 — Style Guide Enforcement](https://flake8.pycqa.org/en/latest/)
- [rich — Terminal Formatting Library](https://rich.readthedocs.io/en/stable/)
- [webcolors — CSS Color Names](https://webcolors.readthedocs.io/en/latest/)

### Multi-Agent Pathfinding
- [Cooperative Pathfinding — David Silver](https://www.davidsilver.uk/wp-content/uploads/2020/03/coop-path-AIIDE.pdf)
- [Multi-Agent Path Finding — Wikipedia](https://en.wikipedia.org/wiki/Multi-agent_pathfinding)

### AI Usage

AI (Claude by Anthropic) was used during this project for the following tasks:

| Task | How AI was used |
|------|----------------|
| **Understanding Dijkstra** | AI explained the algorithm step by step with traced examples before any code was written |
| **Graph class design** | AI suggested the adjacency list structure and the `Zone`/`Connection`/`Graph` class separation |
| **Debugging** | AI reviewed code and identified bugs such as inconsistent `came_from` key types and missing `try/except` blocks |
| **Docstrings** | AI generated Google-style docstrings for all classes and functions based on the existing code |
| **README** | AI generated this README based on project requirements and the actual codebase |

All AI-generated content was reviewed, understood, and validated before being included in the project. No code was blindly copy-pasted — every suggestion was tested and explained during peer discussions.