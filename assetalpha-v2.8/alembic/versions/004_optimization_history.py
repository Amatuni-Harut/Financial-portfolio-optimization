"""004_optimization_history

v1.4: Таблица истории оптимизаций.

Revision ID: 004
Revises: 003
"""
from alembic import op
import sqlalchemy as sa

revision     = "004"
down_revision = "003"
branch_labels = None
depends_on    = None


def upgrade() -> None:
    op.create_table(
        "optimization_history",
        sa.Column("id",           sa.Integer(),     nullable=False),
        sa.Column("username",     sa.String(50),    nullable=True),   # NULL = анон
        sa.Column("tickers",      sa.Text(),        nullable=False),  # JSON-список
        sa.Column("model",        sa.String(30),    nullable=False),
        sa.Column("best_portfolio", sa.String(30),  nullable=True),
        sa.Column("sharpe",       sa.Float(),       nullable=True),
        sa.Column("expected_return", sa.Float(),    nullable=True),
        sa.Column("expected_volatility", sa.Float(),nullable=True),
        sa.Column("budget",       sa.Float(),       nullable=True),
        sa.Column("result_json",  sa.Text(),        nullable=True),   # полный ответ
        sa.Column("created_at",   sa.TIMESTAMP(timezone=True),
                  server_default=sa.text("NOW()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_index("idx_history_user",       "optimization_history", ["username"],   schema="public")
    op.create_index("idx_history_created_at", "optimization_history", ["created_at"], schema="public")


def downgrade() -> None:
    op.drop_table("optimization_history", schema="public")
