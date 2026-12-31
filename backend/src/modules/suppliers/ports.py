"""Public supplier lookup capability."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol
from uuid import UUID

if TYPE_CHECKING:
    from modules.suppliers import SupplierDetails


class SupplierCatalogPort(Protocol):
    def exists(self, supplier_id: UUID) -> bool: ...

    def find_ids_by_name(self, name: str) -> set[UUID]: ...

    def get_many(self, supplier_ids: set[UUID]) -> dict[UUID, SupplierDetails]: ...
