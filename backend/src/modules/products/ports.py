"""Public product lookup capability."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol
from uuid import UUID

if TYPE_CHECKING:
    from modules.products import ProductDetails


class ProductCatalogPort(Protocol):
    def list_all(self) -> list[ProductDetails]:
        """Return the public details for every catalog product."""
        ...

    def exists(self, product_id: UUID) -> bool: ...

    def get_many(self, product_ids: set[UUID]) -> dict[UUID, ProductDetails]: ...
