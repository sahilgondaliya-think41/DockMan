# DockMan

DockMan is a modular monolith starter with a FastAPI backend, React and TypeScript frontend, PostgreSQL database, and Alembic migrations.

## Prerequisites

For the container workflow, install Docker Engine or Docker Desktop with the Docker Compose plugin. For running services directly on your machine, install Python 3.12, Node.js 22 with npm, and PostgreSQL 17.

## Start the local environment with Docker

From the repository root, create your local environment file and start the services:

```sh
cp .env.example .env
make up
```

Compose builds and starts PostgreSQL, the FastAPI backend, the Vite-built frontend, and an Nginx reverse proxy. The backend waits for PostgreSQL, applies Alembic migrations, then starts serving requests. Only the proxy port is published to the host.

- Application and API: <http://localhost:8080>
- API health: <http://localhost:8080/api/health>
- Interactive API docs: <http://localhost:8080/docs>

Change `APP_PORT` in `.env` to use a different browser port. PostgreSQL stays inside the Compose network.

Stop the services with `make down`. This keeps the database volume. To stop the services and delete local database data, run `docker compose down --volumes`.

## Run services directly

Start PostgreSQL separately, then create the Python environment and install both projects' dependencies:

```sh
cp .env.example .env
make install
```

Run the API in one terminal:

```sh
cd backend
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload --app-dir src
```

Run the frontend in another terminal:

```sh
cd frontend
npm run dev
```

The Vite development server proxies `/api` to `http://localhost:8000`. Set `DATABASE_URL` and `CORS_ORIGINS` in `.env` or your shell when using different local services or ports. Docker Compose reads the PostgreSQL settings from `.env`.

## Development commands

Run these commands from the repository root:

| Command | Purpose |
| --- | --- |
| `make up` | Build and start the Docker Compose environment |
| `make down` | Stop the Compose services and keep database data |
| `make logs` | Follow service logs |
| `make install` | Create backend virtualenv, install Python dev dependencies, and install frontend packages |
| `make migrate` | Apply Alembic migrations using the local backend environment |
| `make migration message="describe change"` | Generate a migration revision |
| `make test` | Run backend tests |
| `make lint` | Run Ruff and ESLint |
| `make build` | Build the frontend for production |

## Repository layout

- `backend/src/app/` contains API bootstrap and global middleware.
- `backend/src/modules/` contains business modules. Each module owns its rules and use cases and exposes supported capabilities through its public API and ports.
- `backend/src/shared/` contains cross-cutting technical code. `backend/src/integrations/` contains external-system adapters.
- `backend/alembic/` contains migration configuration and revisions.
- `frontend/src/` separates app bootstrap, pages, features, shared components, services, state, hooks, routes, types, and styles.
- `docker/` contains backend and frontend images. `docs/` contains architecture documentation.

Presentation depends on application, application depends on domain, and infrastructure implements ports. A module must not import another module's internal files. See `skills/scalable-modular-monolith/SKILL.md` for contributor guidance.

## Configuration and secrets

`.env.example` documents local settings. `.env` is ignored by Git. Change the example database password for any environment shared beyond your own machine, and never commit credentials or production secrets.
