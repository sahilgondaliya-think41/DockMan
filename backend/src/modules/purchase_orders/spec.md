# Purchase Orders Module Specification

## Purpose

Support finding and viewing seeded purchase orders and provide Receiving with the order data and lifecycle operations it needs. Purchase-order creation, editing, supplier onboarding, and negotiation are outside the MVP.

## Responsibilities

- Search purchase orders by order number or supplier and filter by open or closed status.
- Return order details and ordered product lines for the receiving workspace.
- Determine whether an order can be received.
- Close an order after its receipt is finalized, including when discrepancies remain.
- Preserve closed orders for read-only review.

## Owned data

| Table | Purpose | Essential data |
| --- | --- | --- |
| `purchase_orders` | Order header and lifecycle state | UUID `id`, unique `order_number`, `supplier_id`, `ordered_at`, `status` |
| `purchase_order_lines` | Products and quantities on an order | UUID `id`, `purchase_order_id`, `product_id`, `ordered_quantity` |

Each purchase order belongs to one supplier and contains one or more lines. Each line references one product. A product may appear at most once on a purchase order. An order starts open and may transition to closed after receipt finalization. These are the only valid statuses. Orders and lines are retained for review after closure.

## Dependencies and exposed capabilities

### Depends on

- **Suppliers:** Given supplier IDs on matching orders, return each supplier's ID and display name.
- **Products:** Given product IDs on order lines, return each product's ID, SKU, name, and unit.

If a referenced supplier or product cannot be resolved, the module reports a data-integrity failure. It does not invent or copy missing catalog details.

### Exposes

- **Search orders:** Accept optional status (`open` or `closed`) and search text. Match order number or supplier name and return every match.
- **Read order:** Accept the public order number and return its header, supplier details, and ordered lines with product details and ordered quantities. Return not found when the number has no order.
- **Check receiving eligibility:** Accept the public order number and return eligible only when the order exists and is open. Closed orders are ineligible.
- **Close order:** Accept the public order number after successful receipt finalization and transition it from open to closed. Do not reopen closed orders. A repeated close of the same already-closed order succeeds without changing its state.

Receiving uses the eligibility and close capabilities. No other module changes purchase-order status.

### Transaction contract

Receipt finalization, inventory updates, and purchase-order closure must share one application unit of work and database transaction. The Purchase Orders module participates in the caller's transaction and does not commit independently. If any finalization step fails, the transaction rolls back all receipt, inventory, and order-status changes. A successful request commits them together.

## HTTP API contracts

All endpoints require an authenticated application user. There is one application role and no role-based access checks. Responses show the supplier name and product details resolved through their owning modules.

### `GET /api/purchase-orders`

Search and filter purchase orders for the dashboard.

**Query parameters**

| Name | Required | Values | Meaning |
| --- | --- | --- | --- |
| `status` | No | `open`, `closed` | Filter by lifecycle status. Omitted returns both. |
| `q` | No | Text | Case-insensitive search by order number or supplier name. |

**200 response**

```json
{
  "items": [
    {
      "order_number": "PO-1042",
      "supplier": { "name": "Atlas Supplies" },
      "ordered_at": "2026-12-10T09:00:00Z",
      "status": "open",
      "line_count": 3
    }
  ]
}
```

An ambiguous supplier search returns every matching order. The API does not silently select one.

**Other status codes**

- `401` when the user is not authenticated.
- `422` when `status` is not `open` or `closed`.

### `GET /api/purchase-orders/{order_number}`

Retrieve a purchase order and its lines for viewing or receiving.

**200 response**

```json
{
  "order_number": "PO-1042",
  "supplier": { "name": "Atlas Supplies" },
  "ordered_at": "2026-12-10T09:00:00Z",
  "status": "open",
  "lines": [
    {
      "product": {
        "sku": "KB-001",
        "name": "Keyboards",
        "unit": "each"
      },
      "ordered_quantity": 50
    }
  ]
}
```

**Other status codes**

- `401` when the user is not authenticated.
- `404` when no order has the supplied order number.

Closed orders return `200` with `status: "closed"` and remain read-only. The module has no HTTP endpoint to create, edit, or close orders in the MVP. Closing is available only to Receiving through the module boundary.

## Test scenarios

| Business rule name or statement | Expected test behavior | What this test checks |
| --- | --- | --- |
| Exact order-number search returns matching orders only. | Search `PO-1042` returns that order and no unrelated orders. | Exact order-number matching. |
| Partial order-number search returns every matching order. | Search `104` returns all order numbers containing `104`. | Partial search behavior. |
| Supplier-name search returns all matching orders. | Search `Atlas` returns every order from matching suppliers. | Supplier search through the Suppliers module. |
| Ambiguous supplier search never selects an order silently. | Matching orders from all suppliers are returned. | Ambiguous search handling. |
| Empty search text does not filter results. | Omitted or whitespace-only `q` returns all orders allowed by the status filter. | Query normalization. |
| A valid search with no matches succeeds with an empty result. | `200` with `{"items": []}`. | Empty search results are not treated as errors. |
| Search treats percent and underscore as literal characters. | Searching for `%` or `_` matches only values containing that character. | User text is not interpreted as a SQL pattern. |
| Status filters accept only `open` or `closed`. | Valid values return matching orders; any other value returns `422`. | Query validation and filtering. |
| Open orders with lines are eligible for receiving. | Eligibility result is `eligible`. | Open-order business rule. |
| Closed orders are ineligible for receiving. | Eligibility result is `ineligible`; no receipt is created. | Closed-order protection. |
| Unresolved supplier references are reported as data-integrity failures. | Supplier resolution failure is returned; no fabricated supplier name appears. | Suppliers dependency failure handling. |
| Unresolved product references are reported as data-integrity failures. | Product resolution failure is returned; no incomplete valid order is returned. | Products dependency failure handling. |
| Listing open orders filters out closed orders. | `GET /api/purchase-orders?status=open` returns `200` with open orders only. | Open status filter. |
| Listing closed orders filters out open orders. | `GET /api/purchase-orders?status=closed` returns `200` with closed orders only. | Closed status filter. |
| Omitting status returns both order states. | `GET /api/purchase-orders` returns `200` with open and closed orders. | Default list behavior. |
| API search preserves ambiguous matches. | Search matching multiple suppliers returns every matching order in `items`. | API behavior for ambiguous suppliers. |
| Reading an existing order returns public identifiers and order details only. | `200` with order number, supplier name, product SKU/name/unit, and ordered quantities; no database UUIDs appear. | Public response contract and dependent data resolution. |
| Closed orders remain readable. | Reading a closed order returns `200`, its lines, and `status: "closed"`. | Read-only history after closure. |
| Reading an absent order returns not found. | An unknown order number returns `404`. | Missing resource behavior. |
| API endpoints require authentication. | Unauthenticated list and detail requests return `401`, including detail for an unknown order number. | Authentication enforcement and response precedence. |
| Saved orders and lines preserve their data and associations. | A fresh read returns the same order number, quantities, and relationships. | Database persistence and retrieval. |
| Order number is unique. | Duplicate insert fails; the original order remains unchanged. | Unique constraint. |
| Supplier reference must exist. | Insert referencing an unknown supplier fails. | Supplier relationship integrity. |
| Order-line order reference must exist. | Insert referencing an unknown order fails. | Purchase-order line relationship integrity. |
| Order-line product reference must exist. | Insert referencing an unknown product fails. | Product relationship integrity. |
| Ordered quantity is a positive whole number. | Positive integer succeeds; zero, negative, or fractional quantity fails. | Quantity validation. |
| A product appears at most once per order. | Duplicate product line on one order fails; the same product on another order succeeds. | Per-order line uniqueness. |
| An order can contain multiple distinct products. | Each distinct line is saved and returned exactly once. | Multi-line persistence. |
| An order must contain at least one product line. | An empty order is rejected and no order record is saved. | Required order-line invariant. |
| New orders start open and lifecycle status is limited to open or closed. | A non-open status cannot be used for a new order; the database rejects unsupported stored values. | Valid status values and initial lifecycle state. |
| Closing an order persists its closed state. | A fresh read after closure returns `status: "closed"`. | State transition persistence. |
| Failed closure leaves the order open. | Closure failure returns an error and a fresh read returns `status: "open"`. | Failure atomicity for order status. |
| Referenced supplier and product history remains readable. | Deletion of referenced data fails or retains the details required to read the order. | Historical association integrity. |
| Supplier details come from the Suppliers module. | Response contains the supplier details returned by Suppliers. | Module ownership and supplier interface use. |
| Product details come from the Products module. | Lines contain the details returned by Products while ordered quantity remains unchanged. | Module ownership and product interface use. |
| Receiving can load an open order through the public capability. | Receiving gets the order header and all lines. | Cross-module read contract. |
| Receiving cannot start for a closed order. | Receiving is rejected and no receipt is created. | Cross-module eligibility check. |
| Successful matched receipt finalization closes the order. | Order becomes closed and remains readable from the dashboard. | Receiving-to-Purchase Orders completion flow. |
| Successful discrepant receipt finalization closes the order. | Order becomes closed despite shortage, damage, or excess. | Closure policy for discrepancies. |
| Failed receipt or inventory finalization does not close the order. | Finalization fails, order remains open, and it can be retried. | Cross-module failure atomicity. |
| Repeated successful finalization does not change order state again. | Order remains closed and no additional state change occurs. | Idempotent closure behavior. |

## Out of scope

Purchase-order creation and editing, supplier onboarding, order approval, pricing workflows, multiple receipts, backorders, reopening closed orders, and supplier dispute resolution.
