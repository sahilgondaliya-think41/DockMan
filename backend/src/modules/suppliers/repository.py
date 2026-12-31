"""Supplier records and catalog queries owned by the Suppliers module."""

from uuid import UUID, uuid4

from sqlalchemy import String, Uuid, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from modules.suppliers import SupplierDetails
from shared.database import Base


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class SupplierRecord(Base):
    __tablename__ = "suppliers"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False)


class SqlAlchemySupplierCatalog:
    def __init__(self, session: Session) -> None:
        self._session = session

    def exists(self, supplier_id: UUID) -> bool:
        return self._session.get(SupplierRecord, supplier_id) is not None

    def find_ids_by_name(self, name: str) -> set[UUID]:
        literal_name = _escape_like(name)
        statement = select(SupplierRecord.id).where(
            SupplierRecord.name.ilike(f"%{literal_name}%", escape="\\")
        )
        return set(self._session.scalars(statement))

    def get_many(self, supplier_ids: set[UUID]) -> dict[UUID, SupplierDetails]:
        if not supplier_ids:
            return {}
        statement = select(SupplierRecord).where(SupplierRecord.id.in_(supplier_ids))
        return {
            record.id: SupplierDetails(id=record.id, name=record.name)
            for record in self._session.scalars(statement)
        }
