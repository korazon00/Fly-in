#!/usr/bin/python3

from parser import Parser
from graph import Creator
from find_path import Dijkstra
from simulation import Simulation
import sys


try:
    if len(sys.argv) != 2:
        raise ValueError("Error: Invalid input. "
                         "Please provide exactly one valid file.")
    file = sys.argv[1]
    parser = Parser()
    data = parser.parse(file)
    creator = Creator(data)
    graph = creator.build_graph(data)

    dijkstra = Dijkstra(graph)
    paths = dijkstra.find_paths()
    zones_path = []
    zones_paths = []
    for path in paths:
        for zone in path:
            zones_path.append(graph.zones[zone])
        zones_paths.append(zones_path)
        zones_path = []

    simu = Simulation(graph, zones_paths)
    simu.run()


except (Exception, KeyboardInterrupt) as e:
    print(e)
