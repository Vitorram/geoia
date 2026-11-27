"""add admin flag to users

Revision ID: a31f4ac970be
Revises: 58ad9346c102
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a31f4ac970be"
down_revision: Union[str, Sequence[str], None] = "58ad9346c102"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("is_admin", sa.Boolean(), server_default=sa.text("false"), nullable=False))


def downgrade() -> None:
    op.drop_column("users", "is_admin")
