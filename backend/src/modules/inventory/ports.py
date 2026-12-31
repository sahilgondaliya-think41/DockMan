"""Public Inventory capabilities and persistence contracts."""

from typing import Protocol
from uuid import UUID

from modules.inventory.models import (
    AcceptedReceiptQuantity,
    InventoryBalance,
    InventoryMovement,
)


class InventoryBalancePort(Protocol):
    """Read and write inventory balances within the caller's unit of work."""

    def get_balances(self, product_ids: set[UUID]) -> dict[UUID, InventoryBalance]: ...

    def apply_receipt(
        self, receipt_id: UUID, quantities: list[AcceptedReceiptQuantity]
    ) -> list[InventoryMovement]: ...

    def get_receipt_movements(self, receipt_id: UUID) -> list[InventoryMovement]: ...
