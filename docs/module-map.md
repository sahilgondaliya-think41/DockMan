# Backend Module Map

Levels describe dependencies between backend business modules. A module may depend only on interfaces owned by modules at lower levels. Modules at the same level are independent. Application bootstrap and HTTP transport are outside this map.

## Level 0 — Foundation modules

### Core

- **Responsibility:** Shared application foundations, including user identity and authentication for the single application role.
- **Exposes:** Authenticate users and provide authenticated user identity details.
- **Depends on:** None.

### Suppliers

- **Responsibility:** Supplier information used by purchasing workflows.
- **Exposes:** Retrieve supplier details.
- **Depends on:** None.

### Products

- **Responsibility:** Product catalog information used by purchasing and inventory workflows.
- **Exposes:** List products and retrieve product details.
- **Depends on:** None.

## Level 1 — Operational modules

### Purchase Orders

- **Responsibility:** Purchase orders and their ordered products, including order closure.
- **Exposes:** Find and read purchase orders, check receiving eligibility, and close an order after receiving.
- **Depends on:** Suppliers, Products.

### Inventory

- **Responsibility:** Usable stock balances and stock changes.
- **Exposes:** Read stock balances and apply receipt stock changes once.
- **Depends on:** Products.

## Level 2 — Receiving module

### Receiving

- **Responsibility:** Draft and finalized receipts, quantity verification, discrepancy calculations, review, and confirmation.
- **Exposes:** Start or resume a receipt, record and review quantities, finalize a confirmed receipt, and retrieve completed receipts.
- **Depends on:** Core, Purchase Orders, Inventory.

## Dependency direction

```text
Level 2  Receiving
           ↓
Level 1  Purchase Orders · Inventory
           ↓
Level 0  Core · Suppliers · Products
```

## Module dependencies

```mermaid
graph TD
    subgraph L2[Level 2 · Receiving workflow]
        Receiving[Receiving<br/><small>Record · review · finalize</small>]
    end
    subgraph L1[Level 1 · Operations]
        PurchaseOrders[Purchase Orders<br/><small>Manage orders</small>]
        Inventory[Inventory<br/><small>Track usable stock</small>]
    end
    subgraph L0[Level 0 · Foundations]
        Core[Core<br/><small>Authenticate users</small>]
        Suppliers[Suppliers<br/><small>Manage suppliers</small>]
        Products[Products<br/><small>Manage product catalog</small>]
    end

    Receiving --> Core
    Receiving --> PurchaseOrders
    Receiving --> Inventory
    PurchaseOrders --> Suppliers
    PurchaseOrders --> Products
    Inventory --> Products

    classDef workflow fill:#263c60,stroke:#91b6ff,color:#f0f5ff,stroke-width:2px
    classDef operations fill:#24364a,stroke:#719ac5,color:#edf5ff,stroke-width:1.5px
    classDef foundations fill:#202b3b,stroke:#64758e,color:#e7edf6,stroke-width:1.5px
    class Receiving workflow
    class PurchaseOrders,Inventory operations
    class Core,Suppliers,Products foundations
```

## Data flow

```mermaid
flowchart LR
    Worker[Receiving worker] -->|Login, find order, record quantities, confirm| API[Application API]
    API -->|Authenticate| Core[Core]
    Core -->|Authenticated user| API
    API -->|Search and read order| Orders[Purchase Orders]
    Orders -->|Order and lines| API
    Orders <-->|Supplier details| Suppliers[Suppliers]
    Orders <-->|Product details| Products[Products]
    API -->|Create or update draft, review, finalize| Receiving[Receiving]
    Receiving -->|Validate order and close on finalization| Orders
    Receiving -->|Read or post accepted quantities| Inventory[Inventory]
    Inventory <-->|Product details| Products
    Receiving -->|Review result and receipt status| API
    API -->|Display order, receipt, and result| Worker

    Core --- IdentityData[(User data)]
    Suppliers --- SupplierData[(Supplier data)]
    Products --- ProductData[(Product data)]
    Orders --- OrderData[(Purchase order data)]
    Receiving --- ReceiptData[(Receipt data)]
    Inventory --- InventoryData[(Stock and movement data)]
```
