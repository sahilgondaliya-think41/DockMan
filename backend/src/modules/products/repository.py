"""Product records and catalog queries owned by the Products module."""

from uuid import UUID, uuid4

from sqlalchemy import String, Uuid, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from modules.products import ProductDetails
from shared.database import Base


class ProductRecord(Base):
    __tablename__ = "products"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    sku: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)


class SqlAlchemyProductCatalog:
    def __init__(self, session: Session) -> None:
        self._session = session

    def exists(self, product_id: UUID) -> bool:
        return self._session.get(ProductRecord, product_id) is not None

    def list_all(self) -> list[ProductDetails]:
        """List the catalog in stable name and SKU order."""
        statement = select(ProductRecord).order_by(ProductRecord.name, ProductRecord.sku)
        return [self._to_details(record) for record in self._session.scalars(statement)]

    def get_many(self, product_ids: set[UUID]) -> dict[UUID, ProductDetails]:
        if not product_ids:
            return {}
        statement = select(ProductRecord).where(ProductRecord.id.in_(product_ids))
        return {
            record.id: self._to_details(record)
            for record in self._session.scalars(statement)
        }

    @staticmethod
    def _to_details(record: ProductRecord) -> ProductDetails:
        return ProductDetails(
            id=record.id,
            sku=record.sku,
            name=record.name,
            unit=record.unit,
        )
