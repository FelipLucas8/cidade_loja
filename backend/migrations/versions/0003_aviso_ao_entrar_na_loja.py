"""aviso ao entrar na loja (ex.: entrega em menos de 24 horas)

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-25 22:10:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None

TEXTO = "Compras feitas para Alumínio-SP chegam em menos de 24 horas."


def upgrade() -> None:
    op.add_column('merchant_profiles', sa.Column('notice_enabled', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('merchant_profiles', sa.Column('notice_text', sa.Unicode(length=160), nullable=False, server_default=''))
    # a loja que já existe (Alumínio-SP) começa com o aviso ligado; o texto pode ser mudado em Configurações
    perfis = sa.table('merchant_profiles', sa.column('notice_enabled', sa.Boolean()), sa.column('notice_text', sa.Unicode()))
    op.execute(perfis.update().values(notice_enabled=True, notice_text=TEXTO))


def downgrade() -> None:
    op.drop_column('merchant_profiles', 'notice_text')
    op.drop_column('merchant_profiles', 'notice_enabled')
