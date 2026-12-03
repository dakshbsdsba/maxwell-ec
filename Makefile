.PHONY: install test lint format run clean

install:
	python3 -m pip install -r requirements-dev.txt

test:
	python3 -m pytest

lint:
	python3 -m black --check .
	python3 -m flake8 .

format:
	python3 -m black .

run:
	python3 -m maxwell_ec all --output results

clean:
	rm -rf .pytest_cache __pycache__ maxwell_ec/__pycache__ tests/__pycache__
