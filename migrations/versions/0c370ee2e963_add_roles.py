"""Add roles

Revision ID: 0c370ee2e963
Revises: d0e1d964b2f5
Create Date: 2026-04-09 11:19:46.677635

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0c370ee2e963'
down_revision: Union[str, Sequence[str], None] = 'd0e1d964b2f5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

user_role = sa.Enum("user", "admin", name="user_role")


def upgrade() -> None:
    """Upgrade schema."""
    user_role.create(op.get_bind(), checkfirst=True)
    op.add_column('users', sa.Column("role", user_role, nullable=False, server_default="user"))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users', 'role')
    user_role.drop(op.get_bind(), checkfirst=True)
