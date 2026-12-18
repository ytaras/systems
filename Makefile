.PHONY: develop env test lint format check clean

develop:
	uv sync --locked

env:
	uv sync --locked

test:
	uv run --locked --group notebooks python -m unittest discover -s tests -v

lint:
	uv run --locked ruff check .

format:
	uv run --locked ruff format .

check: lint
	uv run --locked ruff format --check .
	uv run --locked --group notebooks python -m unittest discover -s tests -v

clean:
	rm *~ *.pyc
