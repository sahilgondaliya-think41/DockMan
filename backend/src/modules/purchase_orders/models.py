"""Business records owned by the purchase order module."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4


class PurchaseOrderStatus(StrEnum):
    """Supported purchase-order lifecycle states."""

    OPEN = "open"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class PurchaseOrderLine:
    product_id: UUID
    ordered_quantity: int
    id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True, slots=True)
class PurchaseOrder:
    order_number: str
    supplier_id: UUID
    ordered_at: datetime
    status: PurchaseOrderStatus
    lines: tuple[PurchaseOrderLine, ...]
    id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True, slots=True)
class PurchaseOrderSummary:
    order_number: str
    supplier_name: str
    ordered_at: datetime
    status: PurchaseOrderStatus
    line_count: int


@dataclass(frozen=True, slots=True)
class PurchaseOrderLineDetails:
    sku: str
    name: str
    unit: str
    ordered_quantity: int


@dataclass(frozen=True, slots=True)
class PurchaseOrderDetails:
    order_number: str
    supplier_name: str
    ordered_at: datetime
    status: PurchaseOrderStatus
    lines: tuple[PurchaseOrderLineDetails, ...]
