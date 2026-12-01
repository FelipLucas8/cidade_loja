"""preço original (riscado) do produto, para mostrar desconto

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-26 09:40:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('products', sa.Column('compare_at_cents', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('products', 'compare_at_cents')
