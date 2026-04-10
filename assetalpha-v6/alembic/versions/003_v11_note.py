"""003_v11_note

v1.1: Облигационные ETF добавлены через constants.py.
Изменений в схеме БД нет — bond ETF данные загружаются через yfinance как обычные тикеры.

Revision ID: 003
Revises: 002
"""
revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None

def upgrade() -> None:
    pass  # no schema changes

def downgrade() -> None:
    pass
