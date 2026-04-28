
from parser import Parser
from pprint import pprint

try:
    my_par = Parser()
    print(my_par.parse("file.txt"))
except Exception as e:
    print(e)
