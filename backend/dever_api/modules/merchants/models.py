"""Quem usa a plataforma: comerciantes (lojas), lugares físicos, pessoas, canais e chaves de integração.

Todo dado de negócio das outras tabelas carrega merchant_id. É isso que permite hospedar várias lojas
no mesmo banco hoje e separar o estoque em outro sistema amanhã.
"""
from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from ...core.columns import created, fk, flag, long_text, money, pk, qty, text, updated, when
from ...core.db import Base, UTCDateTime

MERCHANT_STATUS = ("pending", "active", "suspended")
LOCATION_KINDS = ("store", "warehouse")
ROLES = ("owner", "manager", "staff")
CHANNEL_KINDS = ("physical", "online")


class Merchant(Base):
    """Um comércio. Pode ser a própria loja online da plataforma ou uma loja física parceira."""

    __tablename__ = "merchants"
    __table_args__ = (
        sa.CheckConstraint("doc_type IN ('CPF','CNPJ')", name="doc_type"),
        sa.CheckConstraint("status IN ('pending','active','suspended')", name="status"),
        sa.UniqueConstraint("slug"),
    )
    id: Mapped[int] = pk()
    slug: Mapped[str] = text(60)  # usado no endereço da loja: /loja/<slug>
    legal_name: Mapped[str] = text(120)
    trade_name: Mapped[str] = text(80)
    doc_type: Mapped[str] = text(4, default="CPF")
    doc: Mapped[str] = text(14)  # só dígitos; vazio enquanto não preenchido
    status: Mapped[str] = text(12, default="active")
    is_platform_owner: Mapped[bool] = flag(False)  # a loja da própria plataforma
    # Contrato com a plataforma (lojas parceiras): 'own' = a própria loja da plataforma; 'subscription' = mensalidade;
    # 'commission' = grátis ou mensalidade baixa, e uma parte do estoque vendida no e-commerce com comissão por venda.
    plan: Mapped[str] = text(12, default="subscription")
    monthly_fee_cents: Mapped[int] = money()
    billing_status: Mapped[str] = text(10, default="ok")  # 'trial', 'ok' ou 'overdue' (mensalidade em atraso)
    share_buyer_for_invoice: Mapped[bool] = flag(False)  # mostra nome e endereço do comprador ao parceiro, só para ele emitir a nota fiscal
    created_at: Mapped[datetime] = created()


class MerchantProfile(Base):
    """Dados públicos e de configuração da loja (um por comerciante)."""

    __tablename__ = "merchant_profiles"
    merchant_id: Mapped[int] = mapped_column(sa.ForeignKey("merchants.id"), primary_key=True)
    store_name: Mapped[str] = text(80)
    city: Mapped[str] = text(60)
    uf: Mapped[str] = text(2)
    address: Mapped[str] = text(200)
    email: Mapped[str] = text(80)
    whatsapp: Mapped[str] = text(15)
    instagram: Mapped[str] = text(30)
    hours: Mapped[str] = text(80)
    delivery_eta: Mapped[str] = text(140)
    about: Mapped[str] = long_text()
    policy: Mapped[str] = long_text()
    banner_title: Mapped[str] = text(60)
    banner_text: Mapped[str] = text(160)
    accent: Mapped[str] = text(7, default="#111111")
    public_url: Mapped[str] = text(200)
    pix_key: Mapped[str] = text(77)
    pix_key_type: Mapped[str] = text(10)
    pix_name: Mapped[str] = text(25)
    delivery_fee_cents: Mapped[int] = money()
    reserve_hours: Mapped[int] = qty(24)
    pickup_enabled: Mapped[bool] = flag(False)
    pickup_address: Mapped[str] = text(200)
    delivery_city_only: Mapped[bool] = flag(False)
    low_stock_default: Mapped[int] = qty(2)
    hero_mode: Mapped[str] = text(10, default="text")  # topo da loja: 'text' (só texto), 'banner' (imagem fixa) ou 'carousel' (troca sozinho)
    hero_interval: Mapped[int] = qty(5)  # segundos de cada imagem no carrossel
    notice_enabled: Mapped[bool] = flag(False)  # aviso discreto ao entrar na loja (ex.: "chega em menos de 24 horas")
    notice_text: Mapped[str] = text(160)
    updated_at: Mapped[datetime] = updated()


class HeroSlide(Base):
    """Uma imagem do topo da loja. No modo 'banner' vale a primeira ativa; no 'carousel' valem todas as ativas, na ordem."""

    __tablename__ = "hero_slides"
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    position: Mapped[int] = qty()
    image_path: Mapped[str] = text(255)  # versão larga (computador)
    mobile_path: Mapped[str] = text(255)  # versão vertical (celular); vazia = usa a larga
    title: Mapped[str] = text(60)
    subtitle: Mapped[str] = text(160)
    button_label: Mapped[str] = text(30)
    link: Mapped[str] = text(200)  # '#produtos', um caminho da loja (/p/3) ou um site https
    active: Mapped[bool] = flag(True)
    created_at: Mapped[datetime] = created()


class Location(Base):
    """Lugar onde o estoque fica: uma loja física ou um depósito do comerciante."""

    __tablename__ = "locations"
    __table_args__ = (
        sa.CheckConstraint("kind IN ('store','warehouse')", name="kind"),
        sa.UniqueConstraint("merchant_id", "name"),
        sa.UniqueConstraint("id", "merchant_id"),  # permite chave estrangeira composta (mesma loja)
    )
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    name: Mapped[str] = text(80)
    kind: Mapped[str] = text(10, default="store")
    address: Mapped[str] = text(200)
    city: Mapped[str] = text(60)
    uf: Mapped[str] = text(2)
    cep: Mapped[str] = text(8)
    is_default: Mapped[bool] = flag(False)
    active: Mapped[bool] = flag(True)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (sa.UniqueConstraint("email"),)
    id: Mapped[int] = pk()
    email: Mapped[str] = text(120)
    name: Mapped[str] = text(80)
    password_hash: Mapped[str] = text(255)
    is_platform_admin: Mapped[bool] = flag(False)
    active: Mapped[bool] = flag(True)
    created_at: Mapped[datetime] = created()
    last_login_at: Mapped[datetime | None] = when()


class Membership(Base):
    """Quem pode mexer em qual loja, e com qual papel."""

    __tablename__ = "memberships"
    __table_args__ = (sa.CheckConstraint("role IN ('owner','manager','staff')", name="role"),)
    user_id: Mapped[int] = mapped_column(sa.ForeignKey("users.id"), primary_key=True)
    merchant_id: Mapped[int] = mapped_column(sa.ForeignKey("merchants.id"), primary_key=True, index=True)
    role: Mapped[str] = text(10, default="staff")


class Channel(Base):
    """Onde se vende: 'store' (balcão da loja física) e 'online' (e-commerce da plataforma). Outros canais entram depois."""

    __tablename__ = "channels"
    __table_args__ = (
        sa.CheckConstraint("kind IN ('physical','online')", name="kind"),
        sa.UniqueConstraint("code"),
    )
    id: Mapped[int] = pk()
    code: Mapped[str] = text(30)
    name: Mapped[str] = text(60)
    kind: Mapped[str] = text(10, default="online")
    active: Mapped[bool] = flag(True)


class MerchantChannel(Base):
    """Em quais canais o comerciante participa e quanto a plataforma cobra de comissão (em basis points: 1000 = 10%)."""

    __tablename__ = "merchant_channels"
    __table_args__ = (sa.CheckConstraint("commission_bps BETWEEN 0 AND 10000", name="commission_bps"),)
    merchant_id: Mapped[int] = mapped_column(sa.ForeignKey("merchants.id"), primary_key=True)
    channel_id: Mapped[int] = mapped_column(sa.ForeignKey("channels.id"), primary_key=True, index=True)
    enabled: Mapped[bool] = flag(True)
    commission_bps: Mapped[int] = qty(0)


class ApiKey(Base):
    """Chave para o sistema do comerciante (PDV, ERP) conversar com a API. Só o hash fica guardado."""

    __tablename__ = "api_keys"
    __table_args__ = (sa.UniqueConstraint("key_hash"),)
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    name: Mapped[str] = text(80)
    key_prefix: Mapped[str] = text(12)  # primeiros caracteres, para o comerciante reconhecer a chave
    key_hash: Mapped[str] = text(64)
    scopes: Mapped[str] = text(200, default="stock:read stock:write")
    created_at: Mapped[datetime] = created()
    last_used_at: Mapped[datetime | None] = when()
    revoked_at: Mapped[datetime | None] = when()
