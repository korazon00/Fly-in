from rich.console import Console
from rich.text import Text

console = Console()

text = Text()

colors = ["red", "yellow", "green", "cyan", "blue", "magenta"]

message = "RAINBOW"

for i, char in enumerate(message):
    text.append(char, style=colors[i % len(colors)])

console.print(text)