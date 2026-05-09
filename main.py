
from parser import Parser
from graph import Creator
from pprint import pprint
import sys
from find_path import Dijkstra

# try:
file = sys.argv[1]
parser = Parser()
data = parser.parse(file)
creator = Creator(data)
graph = creator.build_graph(data)
print(graph.nb_drones)

dijkstra = Dijkstra(graph)
paths = dijkstra.find_paths()
pprint (paths)

# except Exception as e:
#     print(e)
