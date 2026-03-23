"""005_user_preferences

v2.0: Добавлены колонки favorites_json и last_params_json в таблицу users.

Revision ID: 005
Revises: 004
"""
from alembic import op
import sqlalchemy as sa

revision      = "005"
down_revision = "004"
branch_labels = None
depends_on    = None


def upgrade() -> None:
    op.add_column("users",
        sa.Column("favorites_json",  sa.Text(), nullable=True),
        schema="public"
    )
    op.add_column("users",
        sa.Column("last_params_json", sa.Text(), nullable=True),
        schema="public"
    )


def downgrade() -> None:
    op.drop_column("users", "last_params_json", schema="public")
    op.drop_column("users", "favorites_json",   schema="public")
