"""Create the supplier module's owned table."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261231_01"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table("suppliers"):
        op.create_table(
            "suppliers",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )


def downgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("suppliers"):
        op.drop_table("suppliers")
