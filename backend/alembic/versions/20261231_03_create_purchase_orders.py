"""Create purchase-order tables and the owned lifecycle status type."""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "20261231_03"
down_revision: str | None = "20261231_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table("purchase_orders"):
        op.create_table(
            "purchase_orders",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("order_number", sa.String(length=100), nullable=False),
            sa.Column("supplier_id", sa.Uuid(), nullable=False),
            sa.Column("ordered_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column(
                "status",
                sa.Enum(
                    "open",
                    "closed",
                    name="purchase_order_status",
                    native_enum=True,
                    create_constraint=True,
                ),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("order_number", name="uq_purchase_orders_order_number"),
            sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"]),
        )

    if not sa.inspect(op.get_bind()).has_table("purchase_order_lines"):
        op.create_table(
            "purchase_order_lines",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("purchase_order_id", sa.Uuid(), nullable=False),
            sa.Column("product_id", sa.Uuid(), nullable=False),
            sa.Column("ordered_quantity", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
            sa.ForeignKeyConstraint(["purchase_order_id"], ["purchase_orders.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "purchase_order_id", "product_id", name="uq_purchase_order_lines_product"
            ),
            sa.CheckConstraint(
                "ordered_quantity > 0",
                name="ck_purchase_order_lines_positive_quantity",
            ),
        )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table("purchase_order_lines"):
        op.drop_table("purchase_order_lines")
    if inspector.has_table("purchase_orders"):
        op.drop_table("purchase_orders")
    if op.get_bind().dialect.name == "postgresql":
        postgresql.ENUM(
            "open", "closed", name="purchase_order_status", create_type=False
        ).drop(op.get_bind(), checkfirst=True)
