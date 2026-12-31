"""Create the products module's owned table."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261231_02"
down_revision: str | None = "20261231_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table("products"):
        op.create_table(
            "products",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("sku", sa.String(length=100), nullable=False),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("unit", sa.String(length=50), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("sku"),
        )


def downgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("products"):
        op.drop_table("products")
