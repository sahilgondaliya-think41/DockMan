# Inventory Module Specification

## Purpose

Maintain authoritative usable stock balances and receipt-attributed stock movements. Receiving supplies accepted quantities only after a receipt is ready to finalize.

## Responsibilities

- Provide current usable on-hand quantities for products in the single MVP location.
- Apply accepted receipt quantities to stock only during successful receipt finalization.
- Record each positive stock change against its finalized receipt and product.
- Make repeated receipt posting idempotent and preserve an auditable movement history.
- Keep stock and movement changes atomic with receipt finalization and purchase-order closure.

Inventory does not calculate discrepancies or decide which delivered units are accepted; Receiving owns those rules. Draft receipts do not change inventory.
Inventory never creates or changes receipts or purchase-order status.

## Owned data

| Table | Purpose | Essential data |
| --- | --- | --- |
| `inventory` | Current usable stock by product | UUID `id`, unique `product_id`, non-negative `on_hand_quantity`, `updated_at` |
| `stock_movements` | Accepted stock changes from finalized receipts | UUID `id`, opaque `receipt_id`, `product_id`, positive `quantity_delta`, resulting quantity, `created_at` |

There is one inventory balance per product because the MVP has one location. A missing balance means zero on hand. `product_id` references Products. `receipt_id` is an opaque reference owned by Receiving and has no foreign key: Inventory must not depend upward on the Level 2 Receiving module. A unique `(receipt_id, product_id)` pair prevents posting the same receipt line twice. A movement is recorded only when accepted quantity is positive.

Demo opening balances are seed data, not receipt movements. The MVP has no manual adjustment operation.

## Dependencies and exposed capabilities

### Depends on

- **Products:** List the product catalog and resolve SKU, name, unit, and product identifiers for stock views and reference validation.

Inventory has no dependency on Purchase Orders or Receiving. Receiving calls Inventory through its public capabilities.

Receiving owns the decision that a receipt is finalized and immutable. It sends the finalized receipt reference and accepted product quantities to Inventory through Inventory's public capability. Inventory does not query Receiving's records or depend on its tables. The receipt reference is an opaque value with no foreign key.

### Exposes

- **Read stock:** Return current on-hand quantities by product. A product with no balance row has zero on hand.
- **Apply finalized receipt stock:** Accept a receipt identifier and one accepted quantity per product; increase each balance and record each positive movement exactly once. Reject negative, fractional, duplicate-product, or otherwise invalid quantities. Repeating the same finalized receipt and quantities has no further effect.
- **Read receipt stock changes:** Return the recorded product quantities and resulting balances for a receipt so Receiving can include them in its finalized summary.

Only accepted quantities are posted. Damaged units and usable units above the ordered quantity are excluded. Zero accepted quantity creates no movement. Receiving must send the same immutable final quantities on a retry.

### Finalization flow

1. Receiving validates and explicitly confirms its review, then calculates accepted quantities.
2. Receiving calls Inventory with the finalized receipt reference and accepted product quantities, and asks Purchase Orders to close the order.
3. Inventory resolves product references through Products and applies the balances and movements.
4. The application commits the receipt, stock changes, and order closure together; any failure rolls all of them back.

Receiving calls these lower-level public capabilities. Inventory does not call upward into Receiving or sideways into Purchase Orders.

### Transaction contract

Inventory changes participate in the caller's application unit of work and never commit independently. Receipt finalization, inventory movements, and purchase-order closure commit together or roll back together. A failed finalization leaves all balances and movements unchanged.

## HTTP API contracts

HTTP endpoints require an authenticated application user through the application boundary; Inventory has no direct Core dependency. Responses use product SKU as the public identifier and do not expose database UUIDs. Stock posting and receipt-specific movement lookup are internal module capabilities used by Receiving; they are not HTTP endpoints in the MVP.

### `GET /api/inventory`

List current usable stock for all products, ordered by product name.

**200 response**

```json
{
  "items": [
    {
      "product": {
        "sku": "KB-001",
        "name": "Keyboards",
        "unit": "each"
      },
      "on_hand_quantity": 100,
      "updated_at": "2026-12-10T09:00:00Z"
    }
  ]
}
```

**Other status codes**

- `401` when the user is not authenticated.
- `500` when a product reference cannot be resolved or stock data is inconsistent.

An empty catalog returns `200` with `{"items": []}`. Products with no inventory record appear with `on_hand_quantity: 0` and `updated_at: null`.

## Test scenarios

| Business rule name or statement | Expected test behavior | What this test checks |
| --- | --- | --- |
| Every product is visible in the stock list. | `GET /api/inventory` returns each catalog product and its usable quantity. | Product catalog integration and stock view completeness. |
| Seeded opening stock matches the PRD demo. | Keyboards, monitors, and mice begin with 100, 40, and 75 units respectively. | Demo baseline balances. |
| A product with no balance has zero usable stock. | The product appears with `on_hand_quantity: 0`. | Missing balance behavior. |
| A missing balance has no last-change time. | The product appears with `updated_at: null`. | Sparse balance representation. |
| Stock responses use public product details only. | `200` includes SKU, name, unit, and quantity, with no UUID or internal database fields. | Public response contract. |
| An empty catalog is a valid result. | `200` with `{"items": []}`. | Empty inventory behavior. |
| Unauthenticated stock requests are rejected. | `GET /api/inventory` returns `401`. | HTTP authentication boundary. |
| Stock view resolves product details through Products. | Each returned product's SKU, name, and unit match the Products capability. | Module ownership and dependency use. |
| An unresolved product reference is a data-integrity failure. | The operation returns an error and does not invent product details. | Broken catalog reference handling. |
| Draft receipt activity does not change stock. | Recording or reviewing a draft leaves balances and movements unchanged. | Receiving-to-Inventory boundary. |
| Only accepted units increase usable stock. | Starting with 100, a finalized receipt with 37 accepted units yields 137 on hand. | Accepted quantity application. |
| The PRD demo receipt updates each product by its accepted quantity. | Opening balances 100, 40, and 75 become 137, 60, and 105 for accepted quantities 37, 20, and 30. | Multi-product accepted quantity calculations. |
| Damaged units are excluded from usable stock. | Forty delivered with five damaged adds only the accepted 35 units. | Damaged stock exclusion. |
| Excess usable units are excluded from usable stock. | Fifty-five delivered against fifty ordered adds at most fifty accepted units. | Order quantity cap is honored from Receiving's accepted quantity. |
| Zero accepted quantity changes no balance. | The balance is unchanged and no movement is recorded. | Zero-value posting behavior. |
| Negative, fractional, or boolean accepted quantities are rejected. | The receipt posting fails and no affected balance or movement is saved. | Whole, non-negative quantity validation. |
| A receipt may update multiple products. | All accepted quantities are applied and each positive line has one movement. | Multi-product receipt posting. |
| Duplicate product lines in one receipt posting are rejected as a whole. | No balance or movement is changed. | Atomic input validation. |
| A repeated receipt posting is idempotent. | Repeating the same receipt and quantities leaves balances and movement counts unchanged. | Retry and duplicate-action safety. |
| A product cannot have two movements for the same receipt. | A duplicate `(receipt, product)` insert cannot create a second movement; the balance is increased once. | Movement uniqueness. |
| Accepted stock and its movement are atomic. | If either write fails, neither the balance change nor movement remains. | Local persistence atomicity. |
| Receipt finalization, stock changes, and order closure are atomic. | A failure in any step leaves the receipt unfinalized, stock unchanged, and order open. | Shared application transaction contract. |
| Concurrent distinct receipts do not lose stock updates. | Both receipts succeed, the final balance includes both accepted quantities, and both movements exist. | Concurrent balance update safety. |
| Receipt movement history remains attributable and readable. | Receiving can retrieve the finalized receipt's products, accepted quantities, and resulting balances. | Receipt-to-stock audit trail. |
| Movement history is not rewritten by later receipts. | A later receipt creates separate movements and does not alter earlier movement values. | Historical movement immutability. |

## Out of scope

Multiple warehouses or bins, manual stock adjustments, reservations, transfers, purchase-order creation, discrepancy calculations, damaged-stock disposition, returns, and stock changes from draft or unfinalized receipts.
