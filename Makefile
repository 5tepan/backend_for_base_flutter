.PHONY: install run lint format test

install:
	python3 -m pip install -r requirements-dev.txt

run:
	python3 -m uvicorn app.main:app --host 0.0.0.0 --port $${PORT:-8000} --reload

lint:
	python3 -m ruff check .

format:
	python3 -m ruff format .

test:
	python3 -m pytest -q

