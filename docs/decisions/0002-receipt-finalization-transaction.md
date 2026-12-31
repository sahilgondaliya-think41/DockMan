# ADR 0002: Receipt finalization transaction

## Status

Accepted

## Decision

Receiving owns receipt finalization. Its workflow marks the receipt finalized,
applies accepted quantities through Inventory's public capability, and closes
the purchase order through Purchase Orders within one request-scoped database
unit of work. Modules join the caller's transaction and do not commit
independently. Any failure rolls back the receipt, stock changes, and order
status together.

## Follow-up

When Receiving is implemented, add integration tests for a successful commit
and rollback when any finalization step fails.
