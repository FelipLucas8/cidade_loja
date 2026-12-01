"""Lojas parceiras: plano e cobrança, nota fiscal e retirada das peças no pedido

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-26 19:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

from dever_api.core.db import UTCDateTime

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ADD COLUMN simples (sem recriar a tabela): no SQLite, recriar "merchants" falha porque outras tabelas apontam para ela.
    # Os valores de plan e billing_status são validados pela API (não há CHECK no banco).
    op.add_column('merchants', sa.Column('plan', sa.Unicode(12), nullable=False, server_default='subscription'))
    op.add_column('merchants', sa.Column('monthly_fee_cents', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('merchants', sa.Column('billing_status', sa.Unicode(10), nullable=False, server_default='ok'))
    op.add_column('merchants', sa.Column('share_buyer_for_invoice', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.execute(sa.text("UPDATE merchants SET plan = 'own' WHERE is_platform_owner = :t").bindparams(t=True))
    op.add_column('orders', sa.Column('invoice_number', sa.Unicode(9), nullable=False, server_default=''))
    op.add_column('orders', sa.Column('invoice_key', sa.Unicode(44), nullable=False, server_default=''))
    op.add_column('orders', sa.Column('invoice_at', UTCDateTime(), nullable=True))
    op.add_column('orders', sa.Column('picked_up_at', UTCDateTime(), nullable=True))


def downgrade() -> None:
    for col in ('picked_up_at', 'invoice_at', 'invoice_key', 'invoice_number'):
        op.drop_column('orders', col)
    for col in ('share_buyer_for_invoice', 'billing_status', 'monthly_fee_cents', 'plan'):
        op.drop_column('merchants', col)
