"""Catálogo: produtos, variações (SKU) e fotos. O estoque NÃO mora aqui, mora em inventory."""
from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from ...core.columns import created, fk, flag, long_text, money, pk, qty, text, updated
from ...core.db import Base


class ProductType(Base):
    """Modelo de variação: roupa = Tamanho/Cor, sapato = Número/Cor. merchant_id vazio = modelo da plataforma."""

    __tablename__ = "product_types"
    id: Mapped[int] = pk()
    merchant_id: Mapped[int | None] = fk("merchants.id", null=True)
    name: Mapped[str] = text(60)
    code: Mapped[str] = text(3, default="OUT")  # prefixo do código dos produtos (ROU, CAL...)
    label1: Mapped[str] = text(30, default="Tamanho")
    label2: Mapped[str] = text(30)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (sa.UniqueConstraint("id", "merchant_id"), sa.UniqueConstraint("merchant_id", "code"))
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    type_id: Mapped[int] = fk("product_types.id")
    code: Mapped[str] = mapped_column(sa.Unicode(20), nullable=False)  # ROU-0001, único por loja
    name: Mapped[str] = text(120)
    description: Mapped[str] = long_text()
    category: Mapped[str] = text(80)
    brand: Mapped[str] = text(80)
    supplier: Mapped[str] = text(80)
    low_stock_threshold: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)  # vazio = usa o padrão da loja
    price_cents: Mapped[int] = money()
    compare_at_cents: Mapped[int | None] = money(null=True)  # preço "de" (riscado); vazio = sem desconto. O cliente paga price_cents
    cost_cents: Mapped[int] = money()
    active: Mapped[bool] = flag(True)
    published_online: Mapped[bool] = flag(False)  # o comerciante quer listar no e-commerce da plataforma
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class Variant(Base):
    """A unidade vendável (SKU): camiseta P azul. É a chave do estoque."""

    __tablename__ = "variants"
    __table_args__ = (
        sa.ForeignKeyConstraint(["product_id", "merchant_id"], ["products.id", "products.merchant_id"]),
        sa.UniqueConstraint("merchant_id", "sku"),
        sa.UniqueConstraint("id", "merchant_id"),
        sa.CheckConstraint("price_cents IS NULL OR price_cents >= 0", name="price"),
    )
    id: Mapped[int] = pk()
    product_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    merchant_id: Mapped[int] = fk("merchants.id")
    sku: Mapped[str] = text(40)
    option1: Mapped[str] = text(40)
    option2: Mapped[str] = text(40)
    barcode: Mapped[str] = text(14)  # EAN, útil para o leitor do PDV
    price_cents: Mapped[int | None] = money(null=True)  # vazio = usa o preço do produto
    cost_cents: Mapped[int | None] = money(null=True)
    low_stock_threshold: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    active: Mapped[bool] = flag(True)
    position: Mapped[int] = qty()


class ProductPhoto(Base):
    __tablename__ = "product_photos"
    __table_args__ = (sa.ForeignKeyConstraint(["product_id", "merchant_id"], ["products.id", "products.merchant_id"]),)
    id: Mapped[int] = pk()
    product_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    merchant_id: Mapped[int] = fk("merchants.id")
    position: Mapped[int] = qty()
    original_path: Mapped[str] = text(255)
    main_path: Mapped[str] = text(255)
    alt: Mapped[str] = text(160)
