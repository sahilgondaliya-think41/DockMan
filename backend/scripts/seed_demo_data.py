"""Seed repeatable local purchasing and inventory demo records."""

from sqlalchemy import text

from shared.database import engine

SUPPLIERS = (
    ("10000000-0000-4000-8000-000000000001", "Northstar Industrial Supply"),
    ("10000000-0000-4000-8000-000000000002", "Northstar Safety & Tools"),
    ("10000000-0000-4000-8000-000000000003", "Meridian Office & Packing"),
    ("10000000-0000-4000-8000-000000000004", "Harbor Equipment Co."),
)

PRODUCTS = (
    ("20000000-0000-4000-8000-000000000001", "DM-GLOVE-01", "Nitrile work gloves", "box"),
    ("20000000-0000-4000-8000-000000000002", "DM-DRILL-02", "Cordless impact drill", "unit"),
    ("20000000-0000-4000-8000-000000000003", "DM-BOLT-03", "Stainless fastener set", "pack"),
    ("20000000-0000-4000-8000-000000000004", "DM-LABEL-04", "Thermal shipping labels", "roll"),
    ("20000000-0000-4000-8000-000000000005", "DM-TAPE-05", "Reinforced packing tape", "roll"),
    ("20000000-0000-4000-8000-000000000006", "DM-GLASS-06", "Safety glasses", "pair"),
    ("20000000-0000-4000-8000-000000000007", "DM-CABLE-07", "Reusable cable ties", "pack"),
    ("20000000-0000-4000-8000-000000000008", "DM-LIGHT-08", "Portable work light", "unit"),
    ("20000000-0000-4000-8000-000000000009", "KB-001", "Keyboards", "each"),
    ("20000000-0000-4000-8000-00000000000a", "MN-001", "Monitors", "each"),
    ("20000000-0000-4000-8000-00000000000b", "MS-001", "Mice", "each"),
)

OPENING_BALANCES = (
    ("20000000-0000-4000-8000-000000000009", 100),
    ("20000000-0000-4000-8000-00000000000a", 40),
    ("20000000-0000-4000-8000-00000000000b", 75),
)

ORDERS = (
    (
        "30000000-0000-4000-8000-000000000001",
        "DM-PO-2026-0142",
        SUPPLIERS[0][0],
        "2026-12-26T09:30:00+00:00",
        "open",
    ),
    (
        "30000000-0000-4000-8000-000000000002",
        "DM-PO-2026-0138",
        SUPPLIERS[2][0],
        "2026-12-22T14:15:00+00:00",
        "open",
    ),
    (
        "30000000-0000-4000-8000-000000000003",
        "DM-PO-2026-0129",
        SUPPLIERS[3][0],
        "2026-12-18T11:00:00+00:00",
        "closed",
    ),
    (
        "30000000-0000-4000-8000-000000000004",
        "DM-PO-2026-0123",
        SUPPLIERS[1][0],
        "2026-12-12T08:45:00+00:00",
        "closed",
    ),
    (
        "30000000-0000-4000-8000-000000000005",
        "DM-PO-2026-0116",
        SUPPLIERS[0][0],
        "2026-12-05T16:20:00+00:00",
        "open",
    ),
)

ORDER_LINES = (
    ("40000000-0000-4000-8000-000000000001", ORDERS[0][0], PRODUCTS[0][0], 24),
    ("40000000-0000-4000-8000-000000000002", ORDERS[0][0], PRODUCTS[2][0], 12),
    ("40000000-0000-4000-8000-000000000003", ORDERS[0][0], PRODUCTS[5][0], 18),
    ("40000000-0000-4000-8000-000000000004", ORDERS[1][0], PRODUCTS[3][0], 8),
    ("40000000-0000-4000-8000-000000000005", ORDERS[1][0], PRODUCTS[4][0], 16),
    ("40000000-0000-4000-8000-000000000006", ORDERS[2][0], PRODUCTS[1][0], 4),
    ("40000000-0000-4000-8000-000000000007", ORDERS[2][0], PRODUCTS[7][0], 6),
    ("40000000-0000-4000-8000-000000000008", ORDERS[2][0], PRODUCTS[2][0], 10),
    ("40000000-0000-4000-8000-000000000009", ORDERS[3][0], PRODUCTS[5][0], 30),
    ("40000000-0000-4000-8000-000000000010", ORDERS[3][0], PRODUCTS[6][0], 12),
    ("40000000-0000-4000-8000-000000000011", ORDERS[4][0], PRODUCTS[0][0], 15),
    ("40000000-0000-4000-8000-000000000012", ORDERS[4][0], PRODUCTS[4][0], 9),
)


def seed_demo_data() -> None:
    """Insert stable demo records without duplicating existing seed rows."""
    with engine.begin() as connection:
        for supplier_id, name in SUPPLIERS:
            connection.execute(
                text("INSERT INTO suppliers (id, name) VALUES (:id, :name) ON CONFLICT DO NOTHING"),
                {"id": supplier_id, "name": name},
            )
        for product_id, sku, name, unit in PRODUCTS:
            connection.execute(
                text(
                    "INSERT INTO products (id, sku, name, unit) "
                    "VALUES (:id, :sku, :name, :unit) ON CONFLICT DO NOTHING"
                ),
                {"id": product_id, "sku": sku, "name": name, "unit": unit},
            )
        for product_id, quantity in OPENING_BALANCES:
            connection.execute(
                text(
                    "INSERT INTO inventory (id, product_id, on_hand_quantity) "
                    "VALUES (gen_random_uuid(), :product_id, :quantity) "
                    "ON CONFLICT (product_id) DO NOTHING"
                ),
                {"product_id": product_id, "quantity": quantity},
            )
        for order_id, number, supplier_id, ordered_at, status in ORDERS:
            connection.execute(
                text(
                    "INSERT INTO purchase_orders "
                    "(id, order_number, supplier_id, ordered_at, status) "
                    "VALUES (:id, :number, :supplier_id, :ordered_at, "
                    "CAST(:status AS purchase_order_status)) "
                    "ON CONFLICT DO NOTHING"
                ),
                {
                    "id": order_id,
                    "number": number,
                    "supplier_id": supplier_id,
                    "ordered_at": ordered_at,
                    "status": status,
                },
            )
        for line_id, order_id, product_id, quantity in ORDER_LINES:
            connection.execute(
                text(
                    "INSERT INTO purchase_order_lines "
                    "(id, purchase_order_id, product_id, ordered_quantity) "
                    "VALUES (:id, :order_id, :product_id, :quantity) ON CONFLICT DO NOTHING"
                ),
                {
                    "id": line_id,
                    "order_id": order_id,
                    "product_id": product_id,
                    "quantity": quantity,
                },
            )
    print(
        "Demo data is ready: 4 suppliers, 11 products, 3 opening balances, "
        "5 purchase orders, and 12 lines."
    )


if __name__ == "__main__":
    seed_demo_data()
