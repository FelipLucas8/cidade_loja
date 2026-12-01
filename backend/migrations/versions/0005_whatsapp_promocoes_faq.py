"""WhatsApp: mensagens, aceite de promoções, campanhas e perguntas frequentes

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-26 12:30:00.000000
"""
from alembic import op
import sqlalchemy as sa

from dever_api.core.db import UTCDateTime

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'marketing_contacts',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('merchant_id', sa.Integer(), sa.ForeignKey('merchants.id'), nullable=False),
        sa.Column('phone', sa.Unicode(15), nullable=False),
        sa.Column('name', sa.Unicode(80), nullable=False),
        sa.Column('opted_in', sa.Boolean(), nullable=False),
        sa.Column('source', sa.Unicode(12), nullable=False),
        sa.Column('opted_in_at', UTCDateTime(), nullable=True),
        sa.Column('opted_out_at', UTCDateTime(), nullable=True),
        sa.Column('created_at', UTCDateTime(), nullable=False),
        sa.UniqueConstraint('merchant_id', 'phone'),
    )
    op.create_index('ix_marketing_contacts_merchant_id', 'marketing_contacts', ['merchant_id'])
    op.create_table(
        'promo_campaigns',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('merchant_id', sa.Integer(), sa.ForeignKey('merchants.id'), nullable=False),
        sa.Column('title', sa.Unicode(80), nullable=False),
        sa.Column('body', sa.UnicodeText(), nullable=False),
        sa.Column('segment', sa.Unicode(8), nullable=False),
        sa.Column('created_at', UTCDateTime(), nullable=False),
    )
    op.create_index('ix_promo_campaigns_merchant_id', 'promo_campaigns', ['merchant_id'])
    op.create_table(
        'outbound_messages',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('merchant_id', sa.Integer(), sa.ForeignKey('merchants.id'), nullable=False),
        sa.Column('kind', sa.Unicode(10), nullable=False),
        sa.Column('dedupe_key', sa.Unicode(40), nullable=False),
        sa.Column('checkout_id', sa.Integer(), sa.ForeignKey('checkouts.id'), nullable=True),
        sa.Column('campaign_id', sa.Integer(), sa.ForeignKey('promo_campaigns.id'), nullable=True),
        sa.Column('phone', sa.Unicode(15), nullable=False),
        sa.Column('name', sa.Unicode(80), nullable=False),
        sa.Column('body', sa.UnicodeText(), nullable=False),
        sa.Column('status', sa.Unicode(10), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('error', sa.Unicode(200), nullable=False),
        sa.Column('external_id', sa.Unicode(80), nullable=False),
        sa.Column('created_at', UTCDateTime(), nullable=False),
        sa.Column('sent_at', UTCDateTime(), nullable=True),
        sa.CheckConstraint("kind IN ('compra','promocao')", name=op.f('ck_outbound_messages_kind')),
        sa.CheckConstraint("status IN ('pendente','enviada','falhou','ignorada')", name=op.f('ck_outbound_messages_status')),
        sa.UniqueConstraint('dedupe_key'),
    )
    for col in ('merchant_id', 'checkout_id', 'campaign_id'):
        op.create_index(f'ix_outbound_messages_{col}', 'outbound_messages', [col])
    op.create_table(
        'faq_items',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('merchant_id', sa.Integer(), sa.ForeignKey('merchants.id'), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('question', sa.Unicode(160), nullable=False),
        sa.Column('answer', sa.UnicodeText(), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
    )
    op.create_index('ix_faq_items_merchant_id', 'faq_items', ['merchant_id'])


def downgrade() -> None:
    op.drop_table('faq_items')
    op.drop_table('outbound_messages')
    op.drop_table('promo_campaigns')
    op.drop_table('marketing_contacts')
