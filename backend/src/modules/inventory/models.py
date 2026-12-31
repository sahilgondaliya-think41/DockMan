"""Business records exposed by the Inventory module."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from modules.products import ProductDetails


@dataclass(frozen=True, slots=True)
class InventoryBalance:
    product_id: UUID
    on_hand_quantity: int
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class InventoryStockItem:
    product: ProductDetails
    on_hand_quantity: int
    updated_at: datetime | None


@dataclass(frozen=True, slots=True)
class AcceptedReceiptQuantity:
    product_id: UUID
    quantity: int


@dataclass(frozen=True, slots=True)
class InventoryMovement:
    product_id: UUID
    quantity_delta: int
    resulting_quantity: int


@dataclass(frozen=True, slots=True)
class ReceiptStockResult:
    product: ProductDetails
    accepted_quantity: int
    resulting_quantity: int
