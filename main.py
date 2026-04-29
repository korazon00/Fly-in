
from parser import Parser
from graph import Creator
from pprint import pprint
import sys

try:
    file = sys.argv[1]
    parser = Parser()
    data = parser.parse(file)
    creator = Creator(data)
    graph = creator.build_graph(data)
    print(graph.nb_drones)
    
except Exception as e:
    print(e)
