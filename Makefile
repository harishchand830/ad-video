.DEFAULT_GOAL := help
VENV := .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: help setup fmt lint test run eval clean

help:
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'

setup: ## create the venv, install deps, install pre-commit hooks
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e '.[dev]'
	$(VENV)/bin/pre-commit install
	@test -f .secrets.baseline || $(VENV)/bin/detect-secrets scan > .secrets.baseline

fmt: ## ruff format
	$(VENV)/bin/ruff format src tests eval
	$(VENV)/bin/ruff check --fix src tests eval

lint: ## ruff check + mypy --strict on src/
	$(VENV)/bin/ruff format --check src tests eval
	$(VENV)/bin/ruff check src tests eval
	$(VENV)/bin/mypy --strict src

test: ## unit + contract + integration
	$(PY) -m pytest

run: ## local API on :8080
	$(VENV)/bin/uvicorn storyline.app:create_app --factory --reload --port 8080

eval: ## benchmark harness — deliberately NOT part of `make test`
	$(PY) eval/report.py

clean:
	rm -rf $(VENV) .mypy_cache .ruff_cache .pytest_cache
