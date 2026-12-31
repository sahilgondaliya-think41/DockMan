"""Persistence capability required by purchase order services."""

from typing import Protocol
from uuid import UUID

from modules.purchase_orders.models import PurchaseOrder, PurchaseOrderStatus


class PurchaseOrderRepository(Protocol):
    """Persistence capability whose writes join the caller's transaction."""

    def save(self, order: PurchaseOrder) -> PurchaseOrder: ...

    def get_by_order_number(self, order_number: str) -> PurchaseOrder | None: ...

    def search(
        self,
        status: PurchaseOrderStatus | None,
        order_number_query: str | None,
        supplier_ids: set[UUID],
    ) -> list[PurchaseOrder]: ...

    def set_status(
        self, order_number: str, status: PurchaseOrderStatus
    ) -> PurchaseOrder | None: ...
