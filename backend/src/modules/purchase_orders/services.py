"""Purchase order storage and retrieval services."""

from modules.products import ProductCatalogPort
from modules.purchase_orders.models import (
    PurchaseOrder,
    PurchaseOrderDetails,
    PurchaseOrderLineDetails,
    PurchaseOrderStatus,
    PurchaseOrderSummary,
)
from modules.purchase_orders.ports import (
    PurchaseOrderRepository,
)
from modules.suppliers import SupplierCatalogPort


class InvalidPurchaseOrder(ValueError):
    """Raised when an order contains invalid business data or references."""


class DuplicateOrderNumber(InvalidPurchaseOrder):
    """Raised when an order number is already in use."""


class PurchaseOrderNotFound(LookupError):
    """Raised when an order number does not identify an order."""


class PurchaseOrderDataIntegrityError(RuntimeError):
    """Raised when a referenced catalog record cannot be resolved."""


def store_order(
    order: PurchaseOrder,
    repository: PurchaseOrderRepository,
    suppliers: SupplierCatalogPort,
    products: ProductCatalogPort,
) -> PurchaseOrder:
    if order.status != PurchaseOrderStatus.OPEN:
        raise InvalidPurchaseOrder("A new purchase order must start open")
    if not order.lines:
        raise InvalidPurchaseOrder("A purchase order must contain at least one product line")

    if repository.get_by_order_number(order.order_number) is not None:
        raise DuplicateOrderNumber(f"Order number {order.order_number} already exists")

    if not suppliers.exists(order.supplier_id):
        raise InvalidPurchaseOrder(f"Supplier {order.supplier_id} does not exist")

    product_ids = [line.product_id for line in order.lines]
    if len(product_ids) != len(set(product_ids)):
        raise InvalidPurchaseOrder("A product may appear only once on an order")

    for line in order.lines:
        if type(line.ordered_quantity) is not int or line.ordered_quantity <= 0:
            raise InvalidPurchaseOrder("Ordered quantities must be positive whole numbers")
        if not products.exists(line.product_id):
            raise InvalidPurchaseOrder(f"Product {line.product_id} does not exist")

    return repository.save(order)


def get_order(order_number: str, repository: PurchaseOrderRepository) -> PurchaseOrder | None:
    return repository.get_by_order_number(order_number)


def search_orders(
    repository: PurchaseOrderRepository,
    suppliers: SupplierCatalogPort,
    status: PurchaseOrderStatus | None = None,
    query: str | None = None,
) -> list[PurchaseOrderSummary]:
    normalized_query = query.strip() if query else ""
    supplier_ids = suppliers.find_ids_by_name(normalized_query) if normalized_query else set()
    orders = repository.search(
        status=status,
        order_number_query=normalized_query or None,
        supplier_ids=supplier_ids,
    )
    supplier_details = suppliers.get_many({order.supplier_id for order in orders})
    summaries = []
    for order in orders:
        supplier = supplier_details.get(order.supplier_id)
        if supplier is None:
            raise PurchaseOrderDataIntegrityError(
                f"Supplier {order.supplier_id} referenced by {order.order_number} is missing"
            )
        summaries.append(
            PurchaseOrderSummary(
                order_number=order.order_number,
                supplier_name=supplier.name,
                ordered_at=order.ordered_at,
                status=order.status,
                line_count=len(order.lines),
            )
        )
    return summaries


def get_order_details(
    order_number: str,
    repository: PurchaseOrderRepository,
    suppliers: SupplierCatalogPort,
    products: ProductCatalogPort,
) -> PurchaseOrderDetails | None:
    order = repository.get_by_order_number(order_number)
    if order is None:
        return None

    supplier = suppliers.get_many({order.supplier_id}).get(order.supplier_id)
    if supplier is None:
        raise PurchaseOrderDataIntegrityError(
            f"Supplier {order.supplier_id} referenced by {order.order_number} is missing"
        )

    product_details = products.get_many({line.product_id for line in order.lines})
    detail_lines = []
    for line in order.lines:
        product = product_details.get(line.product_id)
        if product is None:
            raise PurchaseOrderDataIntegrityError(
                f"Product {line.product_id} referenced by {order.order_number} is missing"
            )
        detail_lines.append(
            PurchaseOrderLineDetails(
                sku=product.sku,
                name=product.name,
                unit=product.unit,
                ordered_quantity=line.ordered_quantity,
            )
        )

    return PurchaseOrderDetails(
        order_number=order.order_number,
        supplier_name=supplier.name,
        ordered_at=order.ordered_at,
        status=order.status,
        lines=tuple(detail_lines),
    )


def can_receive_order(order_number: str, repository: PurchaseOrderRepository) -> bool:
    order = repository.get_by_order_number(order_number)
    if order is None:
        raise PurchaseOrderNotFound(order_number)
    return order.status == PurchaseOrderStatus.OPEN


def close_order(order_number: str, repository: PurchaseOrderRepository) -> PurchaseOrder:
    order = repository.set_status(order_number, PurchaseOrderStatus.CLOSED)
    if order is None:
        raise PurchaseOrderNotFound(order_number)
    return order
