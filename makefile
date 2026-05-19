PYTHON = python3

UV = uv

FLAKE = flake8

MYPY = mypy --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

run:
	python3 main.py file.txt