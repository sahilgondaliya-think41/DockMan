# Architecture

DockMan is a modular monolith. The API and frontend are separate deployable processes, while backend business capabilities live in one codebase and share one application composition root.

## Backend dependency direction

```text
Presentation → Application → Domain
Infrastructure → implements application/domain ports
App composition → wires modules and integrations
```

The domain has no dependency on presentation or infrastructure. Cross-module communication uses public module APIs and implementation-independent ports. Keep database access and external-system details behind adapters. The PostgreSQL database is shared operational infrastructure. Modules should own their tables and persistence behavior as the domain grows.

## Runtime

FastAPI serves the HTTP API. Synchronous SQLAlchemy 2.0 provides database access, and Alembic applies schema migrations. Vite 7 builds the React 19 and TypeScript 5.9 application. In the container environment, Nginx is the only published service and routes browser requests to the frontend or `/api` and `/docs` requests to FastAPI. Docker Compose starts PostgreSQL 17 and the application services.

## Configuration

Local environment variables are documented in `.env.example`. `DATABASE_URL` configures database access and `CORS_ORIGINS` configures allowed browser origins. Never put secrets in source control.
