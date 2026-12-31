.PHONY: up down logs install migrate migration seed test lint build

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

seed:
	docker compose run --build --rm backend sh -c "alembic upgrade head && python scripts/seed_demo_data.py"

test:
	cd backend && .venv/bin/pytest

lint:
	cd backend && .venv/bin/ruff check src tests alembic scripts
	cd backend && .venv/bin/python scripts/check_status_enums.py
	cd frontend && npm run lint

build:
	cd frontend && npm run build
