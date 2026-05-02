"""add_analyst_stats_table

Revision ID: e2f3a4b5c6d7
Revises: d5e78f9a1b2c
Create Date: 2026-05-02 07:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e2f3a4b5c6d7'
down_revision: Union[str, None] = 'd5e78f9a1b2c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('analyst_stats',
        sa.Column('analyst_id', sa.String(length=100), nullable=False),
        sa.Column('total_calls', sa.Integer(), nullable=False),
        sa.Column('bullish_calls', sa.Integer(), nullable=False),
        sa.Column('bearish_calls', sa.Integer(), nullable=False),
        sa.Column('neutral_calls', sa.Integer(), nullable=False),
        sa.Column('total_confidence', sa.Float(), nullable=False),
        sa.Column('last_called_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('analyst_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('analyst_stats')
