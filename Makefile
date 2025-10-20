SHELL := /bin/bash

POETRY := . .venv/bin/activate && poetry

.PHONY: install backend-install frontend-install start start-api start-ui test backend-test frontend-test lint backend-lint frontend-lint format clean

install: backend-install frontend-install

backend-install:
	$(POETRY) install --with dev --extras csv

frontend-install:
	cd frontend && npm install

start: start-api start-ui

start-api:
	$(POETRY) run uvicorn backend.app.main:app --reload

start-ui:
	cd frontend && npm run dev

test: backend-test frontend-test

backend-test:
	$(POETRY) run pytest

frontend-test:
	cd frontend && npm run test -- --run

lint: backend-lint frontend-lint

backend-lint:
	$(POETRY) run ruff check backend

frontend-lint:
	cd frontend && npm run lint

format:
	$(POETRY) run ruff format backend
	cd frontend && npm run lint -- --fix

clean:
	find backend -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf frontend/node_modules frontend/dist
