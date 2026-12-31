"""Public supplier details used by dependent business modules."""

from dataclasses import dataclass
from uuid import UUID

from modules.suppliers.ports import SupplierCatalogPort


@dataclass(frozen=True, slots=True)
class SupplierDetails:
    id: UUID
    name: str


__all__ = ["SupplierCatalogPort", "SupplierDetails"]
