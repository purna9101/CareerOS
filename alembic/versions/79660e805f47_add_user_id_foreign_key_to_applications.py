"""add user_id foreign key to applications

Revision ID: 79660e805f47
Revises: 5f43537b1127
Create Date: 2026-11-21 10:49:49.054959

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '79660e805f47'
down_revision: Union[str, Sequence[str], None] = '5f43537b1127'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('applications', sa.Column('user_id', sa.Integer(), nullable=False))
    op.create_foreign_key(
        'fk_applications_user_id_users',
        'applications',
        'users',
        ['user_id'],
        ['id'],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('fk_applications_user_id_users', 'applications', type_='foreignkey')
    op.drop_column('applications', 'user_id')
    # ### end Alembic commands ###
