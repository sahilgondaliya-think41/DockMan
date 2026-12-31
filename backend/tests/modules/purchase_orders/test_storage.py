from collections.abc import Iterator
from datetime import datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.dev_auth import DevelopmentAuthenticationAdapter
from app.main import app
from modules.products.repository import ProductRecord, SqlAlchemyProductCatalog
from modules.purchase_orders import (
    DuplicateOrderNumber,
    InvalidPurchaseOrder,
    PurchaseOrder,
    PurchaseOrderDataIntegrityError,
    PurchaseOrderLine,
    can_receive_order,
    close_order,
    get_order,
    get_order_details,
    search_orders,
    store_order,
)
from modules.purchase_orders.repository import (
    PurchaseOrderLineRecord,
    PurchaseOrderRecord,
    SqlAlchemyPurchaseOrderRepository,
)
from modules.suppliers.repository import SqlAlchemySupplierCatalog, SupplierRecord
from shared.database import Base, get_db


class ReferenceCatalog:
    def __init__(self, identifiers: set[UUID]) -> None:
        self._identifiers = identifiers

    def exists(self, identifier: UUID) -> bool:
        return identifier in self._identifiers


@pytest.fixture
def sessions() -> Iterator[sessionmaker[Session]]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(engine)
    engine.dispose()


def make_order(
    order_number: str = "PO-1042",
    supplier_id: UUID | None = None,
    lines: tuple[PurchaseOrderLine, ...] | None = None,
) -> PurchaseOrder:
    return PurchaseOrder(
        order_number=order_number,
        supplier_id=supplier_id or uuid4(),
        ordered_at=datetime(2026, 12, 10, 9, 0),
        status="open",
        lines=lines
        or (
            PurchaseOrderLine(product_id=uuid4(), ordered_quantity=50),
            PurchaseOrderLine(product_id=uuid4(), ordered_quantity=20),
        ),
    )


def store_with_valid_references(
    order: PurchaseOrder,
    repository: SqlAlchemyPurchaseOrderRepository,
) -> PurchaseOrder:
    return store_order(
        order,
        repository,
        ReferenceCatalog({order.supplier_id}),
        ReferenceCatalog({line.product_id for line in order.lines}),
    )


def count_rows(sessions: sessionmaker[Session], model: type) -> int:
    with sessions() as session:
        return session.scalar(select(func.count()).select_from(model)) or 0


@pytest.fixture
def browser_auth_adapter() -> Iterator[str]:
    token = "browser-test-token"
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
def anonymous_api_client(
    sessions: sessionmaker[Session],
    browser_auth_adapter: str,
) -> Iterator[TestClient]:
    def override_database_session() -> Iterator[Session]:
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = override_database_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def api_client(
    anonymous_api_client: TestClient,
    browser_auth_adapter: str,
) -> TestClient:
    response = anonymous_api_client.post(
        "/api/dev-auth/login",
        json={"token": browser_auth_adapter},
    )
    assert response.status_code == 200
    assert response.json() == {"authenticated": True}
    return anonymous_api_client


def seed_catalog_order(
    sessions: sessionmaker[Session],
    order_number: str,
    supplier_name: str,
    status: str = "open",
) -> PurchaseOrder:
    supplier_id = uuid4()
    product_id = uuid4()
    order = make_order(
        order_number=order_number,
        supplier_id=supplier_id,
        lines=(PurchaseOrderLine(product_id=product_id, ordered_quantity=12),),
    )
    with sessions.begin() as session:
        session.add(SupplierRecord(id=supplier_id, name=supplier_name))
        session.add(
            ProductRecord(
                id=product_id,
                sku=f"SKU-{order_number}",
                name="Keyboard",
                unit="each",
            )
        )
        order = PurchaseOrder(
            id=order.id,
            order_number=order.order_number,
            supplier_id=order.supplier_id,
            ordered_at=order.ordered_at,
            status="open",
            lines=order.lines,
        )
        repository = SqlAlchemyPurchaseOrderRepository(session)
        store_order(
            order,
            repository,
            SqlAlchemySupplierCatalog(session),
            SqlAlchemyProductCatalog(session),
        )
        if status == "closed":
            order = close_order(order_number, repository)
    return order


def test_store_order_retrieves_header_and_all_lines(sessions: sessionmaker[Session]) -> None:
    order = make_order()
    with sessions.begin() as session:
        saved = store_with_valid_references(
            order,
            SqlAlchemyPurchaseOrderRepository(session),
        )

    with sessions() as session:
        retrieved = get_order(
            "PO-1042",
            SqlAlchemyPurchaseOrderRepository(session),
        )

    assert retrieved is not None
    assert saved.id == order.id
    assert saved.order_number == order.order_number
    assert saved.supplier_id == order.supplier_id
    assert saved.ordered_at == order.ordered_at
    assert saved.status == order.status
    assert retrieved.id == order.id
    assert retrieved.order_number == order.order_number
    assert retrieved.supplier_id == order.supplier_id
    assert retrieved.ordered_at == order.ordered_at
    assert retrieved.status == order.status
    assert len(retrieved.lines) == len(order.lines)
    assert {(line.id, line.product_id, line.ordered_quantity) for line in retrieved.lines} == {
        (line.id, line.product_id, line.ordered_quantity) for line in order.lines
    }


def test_duplicate_order_number_is_rejected_without_partial_records(
    sessions: sessionmaker[Session],
) -> None:
    original = make_order()
    duplicate = make_order(order_number=original.order_number)
    with sessions.begin() as session:
        store_with_valid_references(original, SqlAlchemyPurchaseOrderRepository(session))

    with sessions() as session, pytest.raises(DuplicateOrderNumber):
        store_with_valid_references(duplicate, SqlAlchemyPurchaseOrderRepository(session))

    assert count_rows(sessions, PurchaseOrderRecord) == 1
    assert count_rows(sessions, PurchaseOrderLineRecord) == len(original.lines)


def test_database_enforces_unique_order_number(sessions: sessionmaker[Session]) -> None:
    order = make_order(lines=())
    first = PurchaseOrderRecord(
        id=order.id,
        order_number=order.order_number,
        supplier_id=order.supplier_id,
        ordered_at=order.ordered_at,
        status=order.status,
    )
    second = PurchaseOrderRecord(
        id=uuid4(),
        order_number=order.order_number,
        supplier_id=order.supplier_id,
        ordered_at=order.ordered_at,
        status=order.status,
    )
    with sessions.begin() as session:
        session.add(first)

    with pytest.raises(IntegrityError):
        with sessions.begin() as session:
            session.add(second)

    assert count_rows(sessions, PurchaseOrderRecord) == 1
    assert count_rows(sessions, PurchaseOrderLineRecord) == 0


def test_unknown_supplier_is_rejected_without_saving_order(sessions: sessionmaker[Session]) -> None:
    order = make_order()
    with sessions() as session, pytest.raises(InvalidPurchaseOrder, match="Supplier"):
        store_order(
            order,
            SqlAlchemyPurchaseOrderRepository(session),
            ReferenceCatalog(set()),
            ReferenceCatalog({line.product_id for line in order.lines}),
        )

    assert count_rows(sessions, PurchaseOrderRecord) == 0
    assert count_rows(sessions, PurchaseOrderLineRecord) == 0


def test_unknown_product_is_rejected_without_saving_any_lines(
    sessions: sessionmaker[Session],
) -> None:
    order = make_order()
    known_products = {order.lines[0].product_id}
    with sessions() as session, pytest.raises(InvalidPurchaseOrder, match="Product"):
        store_order(
            order,
            SqlAlchemyPurchaseOrderRepository(session),
            ReferenceCatalog({order.supplier_id}),
            ReferenceCatalog(known_products),
        )

    assert count_rows(sessions, PurchaseOrderRecord) == 0
    assert count_rows(sessions, PurchaseOrderLineRecord) == 0


def test_duplicate_product_on_one_order_is_rejected_without_saving(
    sessions: sessionmaker[Session],
) -> None:
    product_id = uuid4()
    order = make_order(
        lines=(
            PurchaseOrderLine(product_id=product_id, ordered_quantity=10),
            PurchaseOrderLine(product_id=product_id, ordered_quantity=20),
        )
    )
    with sessions() as session, pytest.raises(InvalidPurchaseOrder, match="only once"):
        store_with_valid_references(order, SqlAlchemyPurchaseOrderRepository(session))

    assert count_rows(sessions, PurchaseOrderRecord) == 0
    assert count_rows(sessions, PurchaseOrderLineRecord) == 0


def test_database_enforces_one_line_per_product_on_an_order(
    sessions: sessionmaker[Session],
) -> None:
    product_id = uuid4()
    order = make_order(
        lines=(
            PurchaseOrderLine(product_id=product_id, ordered_quantity=10),
            PurchaseOrderLine(product_id=product_id, ordered_quantity=20),
        )
    )
    record = PurchaseOrderRecord(
        id=order.id,
        order_number=order.order_number,
        supplier_id=order.supplier_id,
        ordered_at=order.ordered_at,
        status=order.status,
        lines=[
            PurchaseOrderLineRecord(
                id=line.id,
                product_id=line.product_id,
                ordered_quantity=line.ordered_quantity,
            )
            for line in order.lines
        ],
    )

    with pytest.raises(IntegrityError):
        with sessions.begin() as session:
            session.add(record)

    assert count_rows(sessions, PurchaseOrderRecord) == 0
    assert count_rows(sessions, PurchaseOrderLineRecord) == 0


@pytest.mark.parametrize("quantity", [0, -1, 1.5, True])
def test_non_positive_or_non_whole_quantity_is_rejected_without_saving(
    sessions: sessionmaker[Session],
    quantity: int | float | bool,
) -> None:
    order = make_order(lines=(PurchaseOrderLine(product_id=uuid4(), ordered_quantity=quantity),))
    with sessions() as session, pytest.raises(InvalidPurchaseOrder, match="positive whole"):
        store_with_valid_references(order, SqlAlchemyPurchaseOrderRepository(session))

    assert count_rows(sessions, PurchaseOrderRecord) == 0
    assert count_rows(sessions, PurchaseOrderLineRecord) == 0


@pytest.mark.parametrize("quantity", [0, -1, 1.5])
def test_database_rejects_invalid_quantity_even_when_service_is_bypassed(
    sessions: sessionmaker[Session],
    quantity: int | float,
) -> None:
    order = make_order(lines=(PurchaseOrderLine(product_id=uuid4(), ordered_quantity=1),))
    line = PurchaseOrderLineRecord(
        id=order.lines[0].id,
        product_id=order.lines[0].product_id,
        ordered_quantity=quantity,
    )
    record = PurchaseOrderRecord(
        id=order.id,
        order_number=order.order_number,
        supplier_id=order.supplier_id,
        ordered_at=order.ordered_at,
        status=order.status,
        lines=[line],
    )

    with pytest.raises(IntegrityError):
        with sessions.begin() as session:
            session.add(record)

    assert count_rows(sessions, PurchaseOrderRecord) == 0
    assert count_rows(sessions, PurchaseOrderLineRecord) == 0


def test_search_matches_order_number_and_all_matching_supplier_names(
    sessions: sessionmaker[Session],
) -> None:
    seed_catalog_order(sessions, "PO-1042", "Atlas Supplies")
    seed_catalog_order(sessions, "PO-1043", "Atlas Industrial", status="closed")
    seed_catalog_order(sessions, "PO-2001", "Northwind")

    with sessions() as session:
        results = search_orders(
            SqlAlchemyPurchaseOrderRepository(session),
            SqlAlchemySupplierCatalog(session),
            query="Atlas",
        )

    assert {order.order_number for order in results} == {"PO-1042", "PO-1043"}
    assert {order.supplier_name for order in results} == {"Atlas Supplies", "Atlas Industrial"}


def test_search_applies_status_and_order_number_filters(
    sessions: sessionmaker[Session],
) -> None:
    seed_catalog_order(sessions, "PO-1042", "Atlas Supplies")
    seed_catalog_order(sessions, "PO-1043", "Atlas Supplies", status="closed")
    seed_catalog_order(sessions, "PO-2001", "Northwind")

    with sessions() as session:
        results = search_orders(
            SqlAlchemyPurchaseOrderRepository(session),
            SqlAlchemySupplierCatalog(session),
            status="open",
            query="104",
        )

    assert [order.order_number for order in results] == ["PO-1042"]
    assert results[0].status == "open"


def test_order_details_resolve_catalog_values_without_internal_ids(
    sessions: sessionmaker[Session],
) -> None:
    order = seed_catalog_order(sessions, "PO-1042", "Atlas Supplies")
    with sessions() as session:
        details = get_order_details(
            order.order_number,
            SqlAlchemyPurchaseOrderRepository(session),
            SqlAlchemySupplierCatalog(session),
            SqlAlchemyProductCatalog(session),
        )

    assert details is not None
    assert details.order_number == "PO-1042"
    assert details.supplier_name == "Atlas Supplies"
    assert details.lines[0].sku == "SKU-PO-1042"
    assert details.lines[0].name == "Keyboard"
    assert details.lines[0].unit == "each"
    assert details.lines[0].ordered_quantity == 12


def test_order_details_report_unresolved_supplier_reference(
    sessions: sessionmaker[Session],
) -> None:
    order = seed_catalog_order(sessions, "PO-1042", "Atlas Supplies")

    class MissingSupplierCatalog:
        def get_many(self, supplier_ids: set[UUID]) -> dict:
            return {}

    with sessions() as session, pytest.raises(PurchaseOrderDataIntegrityError, match="Supplier"):
        get_order_details(
            order.order_number,
            SqlAlchemyPurchaseOrderRepository(session),
            MissingSupplierCatalog(),  # type: ignore[arg-type]
            SqlAlchemyProductCatalog(session),
        )


def test_order_details_report_unresolved_product_reference(
    sessions: sessionmaker[Session],
) -> None:
    order = seed_catalog_order(sessions, "PO-1042", "Atlas Supplies")

    class MissingProductCatalog:
        def get_many(self, product_ids: set[UUID]) -> dict:
            return {}

    with sessions() as session, pytest.raises(PurchaseOrderDataIntegrityError, match="Product"):
        get_order_details(
            order.order_number,
            SqlAlchemyPurchaseOrderRepository(session),
            SqlAlchemySupplierCatalog(session),
            MissingProductCatalog(),  # type: ignore[arg-type]
        )


def test_api_search_returns_every_supplier_match_and_no_internal_ids(
    sessions: sessionmaker[Session],
    api_client: TestClient,
) -> None:
    seed_catalog_order(sessions, "PO-1042", "Atlas Supplies")
    seed_catalog_order(sessions, "PO-1043", "Atlas Industrial")

    response = api_client.get("/api/purchase-orders", params={"q": "Atlas"})

    assert response.status_code == 200
    payload = response.json()
    assert {item["order_number"] for item in payload["items"]} == {"PO-1042", "PO-1043"}
    assert all("id" not in item for item in payload["items"])
    assert "supplier_id" not in response.text


def test_api_returns_order_details_by_public_order_number(
    sessions: sessionmaker[Session],
    api_client: TestClient,
) -> None:
    seed_catalog_order(sessions, "PO-1042", "Atlas Supplies")

    response = api_client.get("/api/purchase-orders/PO-1042")

    assert response.status_code == 200
    assert response.json() == {
        "order_number": "PO-1042",
        "supplier": {"name": "Atlas Supplies"},
        "ordered_at": "2026-12-10T09:00:00",
        "status": "open",
        "lines": [
            {
                "product": {"sku": "SKU-PO-1042", "name": "Keyboard", "unit": "each"},
                "ordered_quantity": 12,
            }
        ],
    }
    assert "id" not in response.text


def test_api_returns_not_found_for_unknown_order_number(api_client: TestClient) -> None:
    response = api_client.get("/api/purchase-orders/PO-UNKNOWN")

    assert response.status_code == 404


def test_api_rejects_invalid_status_filter(api_client: TestClient) -> None:
    response = api_client.get("/api/purchase-orders", params={"status": "pending"})

    assert response.status_code == 422


def test_purchase_order_list_requires_authentication(anonymous_api_client: TestClient) -> None:
    response = anonymous_api_client.get("/api/purchase-orders")

    assert response.status_code == 401


def test_purchase_order_detail_requires_authentication_even_for_unknown_order(
    anonymous_api_client: TestClient,
) -> None:
    response = anonymous_api_client.get("/api/purchase-orders/PO-UNKNOWN")

    assert response.status_code == 401


def test_invalid_dev_login_does_not_authenticate(
    anonymous_api_client: TestClient,
) -> None:
    login_response = anonymous_api_client.post(
        "/api/dev-auth/login",
        json={"token": "invalid-token"},
    )
    orders_response = anonymous_api_client.get("/api/purchase-orders")

    assert login_response.status_code == 401
    assert orders_response.status_code == 401


def test_dev_login_sets_http_only_cookie_and_authenticates_browser(
    anonymous_api_client: TestClient,
    browser_auth_adapter: str,
) -> None:
    response = anonymous_api_client.post(
        "/api/dev-auth/login",
        json={"token": browser_auth_adapter},
    )
    orders_response = anonymous_api_client.get("/api/purchase-orders")

    assert response.status_code == 200
    assert response.json() == {"authenticated": True}
    assert "httponly" in response.headers["set-cookie"].lower()
    assert orders_response.status_code == 200


def test_logout_clears_browser_authentication(api_client: TestClient) -> None:
    logout_response = api_client.post("/api/dev-auth/logout")
    orders_response = api_client.get("/api/purchase-orders")

    assert logout_response.status_code == 204
    assert orders_response.status_code == 401


def test_dev_auth_endpoints_are_disabled_outside_development(
    anonymous_api_client: TestClient,
    browser_auth_adapter: str,
) -> None:
    app.state.app_env = "production"
    response = anonymous_api_client.post(
        "/api/dev-auth/login",
        json={"token": browser_auth_adapter},
    )

    assert response.status_code == 404


def test_open_order_is_receivable_and_closed_order_is_not(
    sessions: sessionmaker[Session],
) -> None:
    open_order = seed_catalog_order(sessions, "PO-OPEN", "Atlas Supplies")
    closed_order = seed_catalog_order(sessions, "PO-CLOSED", "Atlas Supplies", status="closed")

    with sessions() as session:
        repository = SqlAlchemyPurchaseOrderRepository(session)
        assert can_receive_order(open_order.order_number, repository) is True
        assert can_receive_order(closed_order.order_number, repository) is False


def test_close_order_is_idempotent_and_order_remains_readable(
    sessions: sessionmaker[Session],
) -> None:
    order = seed_catalog_order(sessions, "PO-1042", "Atlas Supplies")
    with sessions.begin() as session:
        first_close = close_order(
            order.order_number,
            SqlAlchemyPurchaseOrderRepository(session),
        )
    with sessions.begin() as session:
        second_close = close_order(
            order.order_number,
            SqlAlchemyPurchaseOrderRepository(session),
        )
    with sessions() as session:
        retrieved = get_order(order.order_number, SqlAlchemyPurchaseOrderRepository(session))

    assert first_close.status == "closed"
    assert second_close.status == "closed"
    assert retrieved is not None
    assert retrieved.status == "closed"


def test_rolled_back_receipt_finalization_leaves_order_open(
    sessions: sessionmaker[Session],
) -> None:
    order = seed_catalog_order(sessions, "PO-1042", "Atlas Supplies")

    with pytest.raises(RuntimeError, match="receipt finalization failed"):
        with sessions.begin() as session:
            close_order(order.order_number, SqlAlchemyPurchaseOrderRepository(session))
            raise RuntimeError("receipt finalization failed")

    with sessions() as session:
        assert can_receive_order(order.order_number, SqlAlchemyPurchaseOrderRepository(session))
