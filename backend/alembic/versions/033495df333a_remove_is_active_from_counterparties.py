
"""remove is_active from counterparties

Revision ID: 033495df333a
Revises: b36869d8b004
Create Date: 2026-12-13 18:26:03.342641
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '033495df333a'
down_revision: Union[str, Sequence[str], None] = 'b36869d8b004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    columns = {
        column["name"]
        for column in inspector.get_columns("counterparties")
    }

    if "is_active" in columns:
        op.drop_column("counterparties", "is_active")


def downgrade() -> None:
    op.add_column(
        'counterparties',
        sa.Column(
            'is_active',
            sa.Boolean(),
            server_default=sa.text('true'),
            nullable=False
        )
    )
