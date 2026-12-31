"""SQLAlchemy storage for purchase orders and their lines."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    or_,
    select,
)
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship, selectinload

from modules.purchase_orders.models import PurchaseOrder, PurchaseOrderLine, PurchaseOrderStatus
from shared.database import Base


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class PurchaseOrderRecord(Base):
    __tablename__ = "purchase_orders"
    __table_args__ = (UniqueConstraint("order_number", name="uq_purchase_orders_order_number"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    order_number: Mapped[str] = mapped_column(String(100), nullable=False)
    supplier_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("suppliers.id"), nullable=False
    )
    ordered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[PurchaseOrderStatus] = mapped_column(
        SqlEnum(
            PurchaseOrderStatus,
            name="purchase_order_status",
            values_callable=lambda statuses: [status.value for status in statuses],
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    lines: Mapped[list["PurchaseOrderLineRecord"]] = relationship(
        back_populates="purchase_order",
        cascade="all, delete-orphan",
        order_by="PurchaseOrderLineRecord.id",
    )


class PurchaseOrderLineRecord(Base):
    __tablename__ = "purchase_order_lines"
    __table_args__ = (
        UniqueConstraint(
            "purchase_order_id", "product_id", name="uq_purchase_order_lines_product"
        ),
        CheckConstraint(
            "ordered_quantity > 0 AND ordered_quantity = CAST(ordered_quantity AS INTEGER)",
            name="ck_purchase_order_lines_positive_whole_quantity",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    purchase_order_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("purchase_orders.id"), nullable=False
    )
    product_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id"), nullable=False
    )
    ordered_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    purchase_order: Mapped[PurchaseOrderRecord] = relationship(back_populates="lines")


class SqlAlchemyPurchaseOrderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, order: PurchaseOrder) -> PurchaseOrder:
        record = PurchaseOrderRecord(
            id=order.id,
            order_number=order.order_number,
            supplier_id=order.supplier_id,
            ordered_at=order.ordered_at,
            status=order.status,
            lines=[
                PurchaseOrderLineRecord(
                    id=line.id,
                    product_id=line.product_id,
                    ordered_quantity=line.ordered_quantity,
                )
                for line in order.lines
            ],
        )
        self._session.add(record)
        self._session.flush()
        return self._to_model(record)

    def get_by_order_number(self, order_number: str) -> PurchaseOrder | None:
        statement = (
            select(PurchaseOrderRecord)
            .where(PurchaseOrderRecord.order_number == order_number)
            .options(selectinload(PurchaseOrderRecord.lines))
        )
        record = self._session.scalar(statement)
        if record is None:
            return None
        return self._to_model(record)

    def search(
        self,
        status: PurchaseOrderStatus | None,
        order_number_query: str | None,
        supplier_ids: set[UUID],
    ) -> list[PurchaseOrder]:
        statement = select(PurchaseOrderRecord).options(selectinload(PurchaseOrderRecord.lines))
        if status is not None:
            statement = statement.where(PurchaseOrderRecord.status == status)
        if order_number_query is not None:
            literal_query = _escape_like(order_number_query)
            matches = [
                PurchaseOrderRecord.order_number.ilike(f"%{literal_query}%", escape="\\")
            ]
            if supplier_ids:
                matches.append(PurchaseOrderRecord.supplier_id.in_(supplier_ids))
            statement = statement.where(or_(*matches))
        statement = statement.order_by(PurchaseOrderRecord.ordered_at.desc())
        return [self._to_model(record) for record in self._session.scalars(statement)]

    def set_status(
        self, order_number: str, status: PurchaseOrderStatus
    ) -> PurchaseOrder | None:
        statement = (
            select(PurchaseOrderRecord)
            .where(PurchaseOrderRecord.order_number == order_number)
            .options(selectinload(PurchaseOrderRecord.lines))
        )
        record = self._session.scalar(statement)
        if record is None:
            return None
        record.status = status
        self._session.flush()
        return self._to_model(record)

    @staticmethod
    def _to_model(record: PurchaseOrderRecord) -> PurchaseOrder:
        return PurchaseOrder(
            id=record.id,
            order_number=record.order_number,
            supplier_id=record.supplier_id,
            ordered_at=record.ordered_at,
            status=PurchaseOrderStatus(record.status),
            lines=tuple(
                PurchaseOrderLine(
                    id=line.id,
                    product_id=line.product_id,
                    ordered_quantity=line.ordered_quantity,
                )
                for line in record.lines
            ),
        )
