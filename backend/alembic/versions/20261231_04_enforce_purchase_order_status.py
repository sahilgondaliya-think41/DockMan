"""Upgrade existing purchase-order status columns to the owned enum."""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "20261231_04"
down_revision: str | None = "20261231_03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    status_type = postgresql.ENUM(
        "open", "closed", name="purchase_order_status", create_type=False
    )
    status_type.create(bind, checkfirst=True)
    columns = sa.inspect(bind).get_columns("purchase_orders")
    status_column = next(column for column in columns if column["name"] == "status")
    column_type = status_column["type"]
    if not isinstance(column_type, postgresql.ENUM) or column_type.name != "purchase_order_status":
        op.alter_column(
            "purchase_orders",
            "status",
            existing_type=status_column["type"],
            type_=status_type,
            postgresql_using="status::purchase_order_status",
            existing_nullable=False,
        )


def downgrade() -> None:
    # Revision 03 owns the enum and drops it together with its table.
    pass
