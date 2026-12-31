# ADR 0001: Modular monolith

## Status

Accepted

## Decision

Keep backend business capabilities in one deployable application and enforce ownership through module boundaries, public APIs, and ports. Use a separate React frontend process and PostgreSQL for persistence.

## Rationale

The initial product has no defined business domains. A modular monolith gives those domains clear boundaries without requiring distributed service operations before they are needed.
