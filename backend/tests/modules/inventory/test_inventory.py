from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.dev_auth import DevelopmentAuthenticationAdapter
from app.main import app
from modules.inventory import (
    AcceptedReceiptQuantity,
    InvalidStockPosting,
    apply_finalized_receipt_stock,
    get_receipt_stock_results,
    list_stock,
)
from modules.inventory.repository import (
    InventoryBalanceRecord,
    SqlAlchemyInventoryRepository,
    StockMovementRecord,
)
from modules.products.repository import ProductRecord, SqlAlchemyProductCatalog
from modules.purchase_orders import PurchaseOrder, PurchaseOrderLine, close_order, store_order
from modules.purchase_orders.repository import SqlAlchemyPurchaseOrderRepository
from modules.suppliers.repository import SqlAlchemySupplierCatalog, SupplierRecord
from shared.database import Base, get_db


@pytest.fixture
def sessions() -> Iterator[sessionmaker[Session]]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    _configure_sqlite_transactions(engine)
    Base.metadata.create_all(engine)
    yield sessionmaker(engine)
    engine.dispose()


@pytest.fixture
def browser_auth_adapter() -> Iterator[str]:
    token = "inventory-browser-test-token"
    previous = {
        "app_env": app.state.app_env,
        "authentication_port": app.state.authentication_port,
        "dev_auth_adapter": app.state.dev_auth_adapter,
    }
    adapter = DevelopmentAuthenticationAdapter(token)
    app.state.app_env = "development"
    app.state.authentication_port = adapter
    app.state.dev_auth_adapter = adapter
    yield token
    for name, value in previous.items():
        setattr(app.state, name, value)


@pytest.fixture
def client(
    sessions: sessionmaker[Session], browser_auth_adapter: str
) -> Iterator[TestClient]:
    def override_database_session() -> Iterator[Session]:
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = override_database_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_db, None)


def add_product(
    sessions: sessionmaker[Session], *, sku: str = "KB-001", name: str = "Keyboards"
) -> UUID:
    product_id = uuid4()
    with sessions.begin() as session:
        session.add(
            ProductRecord(id=product_id, sku=sku, name=name, unit="each")
        )
    return product_id


def _configure_sqlite_transactions(engine) -> None:
    @event.listens_for(engine, "connect")
    def disable_driver_transaction_control(connection, _record) -> None:
        connection.isolation_level = None

    @event.listens_for(engine, "begin")
    def begin_transaction(connection) -> None:
        connection.exec_driver_sql("BEGIN")


def test_stock_list_includes_products_without_balance(sessions: sessionmaker[Session]) -> None:
    product_id = add_product(sessions)
    with sessions() as session:
        items = list_stock(
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )

    assert len(items) == 1
    assert items[0].product.sku == "KB-001"
    assert items[0].on_hand_quantity == 0
    assert items[0].updated_at is None
    assert items[0].product.id == product_id


def test_stock_list_returns_balance_for_each_product(sessions: sessionmaker[Session]) -> None:
    first_id = add_product(sessions, sku="KB-001", name="Keyboards")
    second_id = add_product(sessions, sku="MN-001", name="Monitors")
    with sessions.begin() as session:
        session.add_all(
            [
                InventoryBalanceRecord(product_id=first_id, on_hand_quantity=100),
                InventoryBalanceRecord(product_id=second_id, on_hand_quantity=40),
            ]
        )
    with sessions() as session:
        items = list_stock(
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )

    assert [(item.product.sku, item.on_hand_quantity) for item in items] == [
        ("KB-001", 100),
        ("MN-001", 40),
    ]
    assert all(item.updated_at is not None for item in items)


def test_inventory_endpoint_requires_auth_and_hides_database_ids(
    sessions: sessionmaker[Session], client: TestClient, browser_auth_adapter: str
) -> None:
    add_product(sessions)
    assert client.get("/api/inventory").status_code == 401

    login = client.post(
        "/api/dev-auth/login", json={"token": browser_auth_adapter}
    )
    assert login.status_code == 200
    response = client.get("/api/inventory")

    assert response.status_code == 200
    payload = response.json()
    assert payload == {
        "items": [
            {
                "product": {"sku": "KB-001", "name": "Keyboards", "unit": "each"},
                "on_hand_quantity": 0,
                "updated_at": None,
            }
        ]
    }
    assert "id" not in payload["items"][0]
    assert "id" not in payload["items"][0]["product"]


def test_finalized_receipt_applies_positive_quantities_only(
    sessions: sessionmaker[Session],
) -> None:
    product_id = add_product(sessions)
    zero_product_id = add_product(sessions, sku="MN-001", name="Monitors")
    receipt_id = uuid4()
    with sessions.begin() as session:
        results = apply_finalized_receipt_stock(
            receipt_id,
            [
                AcceptedReceiptQuantity(product_id, 37),
                AcceptedReceiptQuantity(zero_product_id, 0),
            ],
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )
    assert results[0].accepted_quantity == 37
    assert results[0].resulting_quantity == 37
    with sessions() as session:
        balances = list(session.scalars(select(InventoryBalanceRecord)))
        movements = list(session.scalars(select(StockMovementRecord)))
    assert [balance.product_id for balance in balances] == [product_id]
    assert [movement.product_id for movement in movements] == [product_id]


@pytest.mark.parametrize("quantity", [-1, 1.5, True])
def test_invalid_accepted_quantity_is_rejected_without_writes(
    sessions: sessionmaker[Session], quantity: int | float | bool
) -> None:
    product_id = add_product(sessions)
    with sessions.begin() as session, pytest.raises(InvalidStockPosting):
        apply_finalized_receipt_stock(
            uuid4(),
            [AcceptedReceiptQuantity(product_id, quantity)],  # type: ignore[arg-type]
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )
    with sessions() as session:
        assert session.scalar(select(func.count()).select_from(InventoryBalanceRecord)) == 0
        assert session.scalar(select(func.count()).select_from(StockMovementRecord)) == 0


def test_duplicate_product_and_unknown_reference_are_rejected_without_writes(
    sessions: sessionmaker[Session],
) -> None:
    product_id = add_product(sessions)
    with sessions.begin() as session, pytest.raises(InvalidStockPosting):
        apply_finalized_receipt_stock(
            uuid4(),
            [
                AcceptedReceiptQuantity(product_id, 2),
                AcceptedReceiptQuantity(product_id, 3),
            ],
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )
    with sessions.begin() as session, pytest.raises(RuntimeError, match="unknown product"):
        apply_finalized_receipt_stock(
            uuid4(),
            [AcceptedReceiptQuantity(uuid4(), 0)],
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )
    with sessions() as session:
        assert session.scalar(select(func.count()).select_from(InventoryBalanceRecord)) == 0
        assert session.scalar(select(func.count()).select_from(StockMovementRecord)) == 0


def test_receipt_posting_is_idempotent_and_rejects_changed_retry(
    sessions: sessionmaker[Session],
) -> None:
    product_id = add_product(sessions)
    receipt_id = uuid4()
    quantities = [AcceptedReceiptQuantity(product_id, 7)]
    for _ in range(2):
        with sessions.begin() as session:
            apply_finalized_receipt_stock(
                receipt_id,
                quantities,
                SqlAlchemyProductCatalog(session),
                SqlAlchemyInventoryRepository(session),
            )
    with sessions.begin() as session, pytest.raises(InvalidStockPosting):
        apply_finalized_receipt_stock(
            receipt_id,
            [AcceptedReceiptQuantity(product_id, 8)],
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )
    with sessions() as session:
        balance = session.scalar(select(InventoryBalanceRecord))
        movement_count = session.scalar(select(func.count()).select_from(StockMovementRecord))
    assert balance is not None and balance.on_hand_quantity == 7
    assert movement_count == 1


def test_receipt_results_preserve_resulting_quantity_after_later_receipt(
    sessions: sessionmaker[Session],
) -> None:
    product_id = add_product(sessions)
    first_receipt = uuid4()
    with sessions.begin() as session:
        apply_finalized_receipt_stock(
            first_receipt,
            [AcceptedReceiptQuantity(product_id, 7)],
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )
    with sessions.begin() as session:
        apply_finalized_receipt_stock(
            uuid4(),
            [AcceptedReceiptQuantity(product_id, 5)],
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )
    with sessions() as session:
        results = get_receipt_stock_results(
            first_receipt,
            SqlAlchemyProductCatalog(session),
            SqlAlchemyInventoryRepository(session),
        )
    assert len(results) == 1
    assert results[0].accepted_quantity == 7
    assert results[0].resulting_quantity == 7


def test_stock_and_order_close_roll_back_in_same_unit_of_work(
    sessions: sessionmaker[Session],
) -> None:
    product_id = add_product(sessions)
    supplier_id = uuid4()
    with sessions.begin() as session:
        session.add(SupplierRecord(id=supplier_id, name="Atlas Supplies"))
        order = PurchaseOrder(
            order_number="PO-1042",
            supplier_id=supplier_id,
            ordered_at=datetime(2027, 1, 1),
            status="open",
            lines=(PurchaseOrderLine(product_id=product_id, ordered_quantity=50),),
        )
        store_order(
            order,
            SqlAlchemyPurchaseOrderRepository(session),
            SqlAlchemySupplierCatalog(session),
            SqlAlchemyProductCatalog(session),
        )

    with pytest.raises(RuntimeError, match="simulated finalization failure"):
        with sessions.begin() as session:
            apply_finalized_receipt_stock(
                uuid4(),
                [AcceptedReceiptQuantity(product_id, 37)],
                SqlAlchemyProductCatalog(session),
                SqlAlchemyInventoryRepository(session),
            )
            close_order("PO-1042", SqlAlchemyPurchaseOrderRepository(session))
            raise RuntimeError("simulated finalization failure")

    with sessions() as session:
        assert session.scalar(select(InventoryBalanceRecord)) is None
        assert session.scalar(select(StockMovementRecord)) is None
        from modules.purchase_orders.repository import PurchaseOrderRecord

        order_record = session.scalar(select(PurchaseOrderRecord))
        assert order_record is not None and order_record.status == "open"


def test_concurrent_receipts_preserve_both_increments(tmp_path) -> None:
    database_path = tmp_path / "inventory-concurrency.sqlite"
    engine = create_engine(
        f"sqlite+pysqlite:///{database_path}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    _configure_sqlite_transactions(engine)
    Base.metadata.create_all(engine)
    concurrent_sessions = sessionmaker(engine)
    product_id = uuid4()
    with concurrent_sessions.begin() as session:
        session.add(ProductRecord(id=product_id, sku="KB-001", name="Keyboards", unit="each"))
        session.add(InventoryBalanceRecord(product_id=product_id, on_hand_quantity=100))

    def post(receipt_id: UUID, quantity: int) -> None:
        with concurrent_sessions.begin() as session:
            SqlAlchemyInventoryRepository(session).apply_receipt(
                receipt_id, [AcceptedReceiptQuantity(product_id, quantity)]
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(post, uuid4(), quantity) for quantity in (7, 5)]
        for future in futures:
            future.result()

    with concurrent_sessions() as session:
        balance = session.scalar(select(InventoryBalanceRecord))
        movement_count = session.scalar(select(func.count()).select_from(StockMovementRecord))
    assert balance is not None and balance.on_hand_quantity == 112
    assert movement_count == 2
    engine.dispose()
