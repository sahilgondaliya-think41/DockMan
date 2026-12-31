"""Public product details used by dependent business modules."""

from dataclasses import dataclass
from uuid import UUID

from modules.products.ports import ProductCatalogPort


@dataclass(frozen=True, slots=True)
class ProductDetails:
    id: UUID
    sku: str
    name: str
    unit: str


__all__ = ["ProductCatalogPort", "ProductDetails"]
