"""Inventory persistence records owned by the Inventory module."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
    Uuid,
    func,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from modules.inventory.models import (
    AcceptedReceiptQuantity,
    InventoryBalance,
    InventoryMovement,
)
from shared.database import Base


class InventoryBalanceRecord(Base):
    __tablename__ = "inventory"
    __table_args__ = (
        CheckConstraint(
            "on_hand_quantity >= 0",
            name="ck_inventory_non_negative_quantity",
        ),
        UniqueConstraint("product_id", name="uq_inventory_product_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    product_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id"), nullable=False
    )
    on_hand_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class StockMovementRecord(Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint(
            "quantity_delta > 0",
            name="ck_stock_movements_positive_delta",
        ),
        CheckConstraint(
            "resulting_quantity >= quantity_delta",
            name="ck_stock_movements_result_at_least_delta",
        ),
        UniqueConstraint(
            "receipt_id", "product_id", name="uq_stock_movements_receipt_product"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    # Opaque Receiving reference by design: this column has no FK to a Receiving table.
    receipt_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    product_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id"), nullable=False
    )
    quantity_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    resulting_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SqlAlchemyInventoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_balances(self, product_ids: set[UUID]) -> dict[UUID, InventoryBalance]:
        if not product_ids:
            return {}

        statement = select(InventoryBalanceRecord).where(
            InventoryBalanceRecord.product_id.in_(product_ids)
        )
        return {
            record.product_id: InventoryBalance(
                product_id=record.product_id,
                on_hand_quantity=record.on_hand_quantity,
                updated_at=record.updated_at,
            )
            for record in self._session.scalars(statement)
        }

    def get_receipt_movements(self, receipt_id: UUID) -> list[InventoryMovement]:
        statement = select(StockMovementRecord).where(
            StockMovementRecord.receipt_id == receipt_id
        )
        return [
            InventoryMovement(
                product_id=record.product_id,
                quantity_delta=record.quantity_delta,
                resulting_quantity=record.resulting_quantity,
            )
            for record in self._session.scalars(statement)
        ]

    def apply_receipt(
        self, receipt_id: UUID, quantities: list[AcceptedReceiptQuantity]
    ) -> list[InventoryMovement]:
        """Apply positive deltas atomically without committing the caller's session."""
        movements = []
        with self._session.begin_nested():
            for line in sorted(quantities, key=lambda item: str(item.product_id)):
                resulting_quantity = self._increment_existing_balance(line)
                if resulting_quantity is None:
                    try:
                        with self._session.begin_nested():
                            balance = InventoryBalanceRecord(
                                product_id=line.product_id,
                                on_hand_quantity=line.quantity,
                            )
                            self._session.add(balance)
                            self._session.flush()
                            resulting_quantity = balance.on_hand_quantity
                    except IntegrityError:
                        # A concurrent receipt may have created this product's first
                        # balance after our UPDATE found no row. Increment that row.
                        resulting_quantity = self._increment_existing_balance(line)
                        if resulting_quantity is None:
                            raise

                self._session.add(
                    StockMovementRecord(
                        receipt_id=receipt_id,
                        product_id=line.product_id,
                        quantity_delta=line.quantity,
                        resulting_quantity=resulting_quantity,
                    )
                )
                movements.append(
                    InventoryMovement(
                        product_id=line.product_id,
                        quantity_delta=line.quantity,
                        resulting_quantity=resulting_quantity,
                    )
                )
            self._session.flush()
        return movements

    def _increment_existing_balance(self, line: AcceptedReceiptQuantity) -> int | None:
        statement = (
            update(InventoryBalanceRecord)
            .where(InventoryBalanceRecord.product_id == line.product_id)
            .values(
                on_hand_quantity=InventoryBalanceRecord.on_hand_quantity + line.quantity,
                updated_at=func.now(),
            )
            .returning(InventoryBalanceRecord.on_hand_quantity)
        )
        return self._session.scalar(statement)
