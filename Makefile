.PHONY: up down logs install migrate migration test lint build

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

install:
	cd backend && python -m venv .venv && .venv/bin/pip install -e ".[dev]"
	cd frontend && npm install

migrate:
	cd backend && alembic upgrade head

migration:
	@test -n "$(message)" || (echo "Usage: make migration message='describe change'" && exit 1)
	cd backend && alembic revision --autogenerate -m "$(message)"

test:
	cd backend && .venv/bin/pytest

lint:
	cd backend && .venv/bin/ruff check src tests alembic
	cd frontend && npm run lint

build:
	cd frontend && npm run build
