---
name: scalable-modular-monolith
description: Design or evolve a modular monolith repository with clear business module ownership, explicit public ports, and boundaries that support parallel AI agent development.
metadata:
  short-description: Structure modular monoliths with clear boundaries
---

# Scalable Modular Monolith Structure

Use this skill when creating or reorganizing a repository as a modular monolith, or when adding a module to an existing modular monolith. Adapt names and tools to the repository's technology stack. Preserve established conventions where they satisfy the boundary rules below.

## Repository Layout

Use a clear top-level separation for documentation, frontend, backend, container configuration, and scripts when those parts apply:

```text
project/
├── docs/
├── frontend/
├── backend/
├── docker/
├── scripts/
├── docker-compose.yml
├── Makefile
├── .env.example
└── README.md
```

Keep root documentation actionable. `README.md` covers purpose, setup, architecture, and development commands. `.env.example` documents variable names and safe example values without secrets. Provide a compose environment, Make targets, or scripts only when appropriate to the actual stack. Do not add empty scaffolding for unused technologies.

For a full-stack system, organize `frontend/src/` by application bootstrap, pages, business features, shared UI components, services, state, hooks, routes, types, and styles. Keep feature-specific behavior within its business feature when practical.

Organize `backend/src/` into `app/` for bootstrap and global request concerns, `modules/` for business capabilities, `shared/` for genuinely cross-cutting technical code, and `integrations/` for external-system adapters.

## Business Modules

A module owns its business rules and use cases. Use this layout where it fits the stack:

```text
module/
├── domain/
├── application/
├── infrastructure/
├── presentation/
├── ports/
└── index.*
```

- `domain/` contains business entities, value objects, rules, domain errors, and events.
- `application/` contains use cases, workflows, DTOs, and application services.
- `infrastructure/` implements persistence and technical adapters.
- `presentation/` contains inbound transport concerns such as routes, controllers, validation, and serialization.
- `ports/` defines implementation-independent inbound capabilities and outbound requirements.
- `index.*` exports the supported public module API. Keep internals private.

Ports name capabilities and contracts, such as `AuthorizationPort`, `AuditPort`, or `PaymentPort`. They must not encode a particular database, queue, authentication scheme, framework, or vendor.

## Dependency and Communication Rules

Keep dependencies directed inward: presentation calls application, application uses domain rules, and infrastructure implements the ports required by application or domain. The domain must not depend on presentation or infrastructure.

Modules communicate only through another module's public API or declared ports. Do not import internal files from another module. Connect modules and external integrations in the application composition root, keeping concrete wiring out of business logic. Avoid shared code that hides business ownership. If a capability belongs to one module, keep it there and expose a contract for consumers.

## Agent Workflow

Before editing, inspect the repository and identify the owner of the requested behavior. Check that module's public exports and existing ports, contracts, and tests. If ownership is unclear, resolve it from documented responsibilities and existing usage before changing code. Extend an existing contract when suitable, and avoid speculative abstractions.

Keep each change within the owning module unless a cross-module contract or composition change is required. When that is required, update the contract and its consumers deliberately. Do not bypass a public boundary to reach an internal implementation. Add or update tests at the module boundary and check all affected dependents using the repository's documented commands.

## Architecture Documentation

For systems with multiple modules, maintain `docs/architecture.md` for system boundaries and dependency direction, `docs/module-map.md` for module responsibility, ownership, and relationships, and `docs/api-contracts.md` for shared frontend/backend contracts. Record significant architectural choices in `docs/decisions/` as concise decision records. Keep documentation aligned with implemented boundaries and existing ownership.
