"""topo da loja banner e carrossel

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-25 20:35:13.423555
"""
from alembic import op
import sqlalchemy as sa
import dever_api.core.db


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('hero_slides',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('merchant_id', sa.Integer(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('image_path', sa.Unicode(length=255), nullable=False),
    sa.Column('mobile_path', sa.Unicode(length=255), nullable=False),
    sa.Column('title', sa.Unicode(length=60), nullable=False),
    sa.Column('subtitle', sa.Unicode(length=160), nullable=False),
    sa.Column('button_label', sa.Unicode(length=30), nullable=False),
    sa.Column('link', sa.Unicode(length=200), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('created_at', dever_api.core.db.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['merchant_id'], ['merchants.id'], name=op.f('fk_hero_slides_merchant_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_hero_slides'))
    )
    op.create_index(op.f('ix_hero_slides_merchant_id'), 'hero_slides', ['merchant_id'], unique=False)
    op.add_column('merchant_profiles', sa.Column('hero_mode', sa.Unicode(length=10), nullable=False, server_default='text'))
    op.add_column('merchant_profiles', sa.Column('hero_interval', sa.Integer(), nullable=False, server_default='5'))


def downgrade() -> None:
    op.drop_column('merchant_profiles', 'hero_interval')
    op.drop_column('merchant_profiles', 'hero_mode')
    op.drop_index(op.f('ix_hero_slides_merchant_id'), table_name='hero_slides')
    op.drop_table('hero_slides')
