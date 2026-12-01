"""WhatsApp: mensagens a enviar, quem aceitou receber promoções, campanhas e as perguntas frequentes da loja."""
from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from ...core.columns import created, fk, flag, long_text, pk, qty, text, when
from ...core.db import Base

MESSAGE_KINDS = ("compra", "promocao")
MESSAGE_STATUS = ("pendente", "enviada", "falhou", "ignorada")


class MarketingContact(Base):
    """Quem aceitou (ou depois recusou) receber promoções por WhatsApp. Guarda quando e onde o cliente aceitou."""

    __tablename__ = "marketing_contacts"
    __table_args__ = (sa.UniqueConstraint("merchant_id", "phone"),)
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    phone: Mapped[str] = text(15)  # sempre com 55 na frente, só números
    name: Mapped[str] = text(80)
    opted_in: Mapped[bool] = flag(False)
    source: Mapped[str] = text(12, default="compra")  # 'compra', 'pedido' (página de acompanhamento) ou 'loja' (a loja anotou)
    opted_in_at: Mapped[datetime | None] = when()
    opted_out_at: Mapped[datetime | None] = when()
    created_at: Mapped[datetime] = created()


class PromoCampaign(Base):
    __tablename__ = "promo_campaigns"
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    title: Mapped[str] = text(80)
    body: Mapped[str] = long_text()
    segment: Mapped[str] = text(8, default="todos")
    created_at: Mapped[datetime] = created()


class OutboundMessage(Base):
    """Uma mensagem de WhatsApp. 'compra' sai uma vez por compra; 'promocao' é uma por cliente de cada campanha."""

    __tablename__ = "outbound_messages"
    __table_args__ = (
        sa.CheckConstraint("kind IN ('compra','promocao')", name="kind"),
        sa.CheckConstraint("status IN ('pendente','enviada','falhou','ignorada')", name="status"),
        sa.UniqueConstraint("dedupe_key"),  # a mensagem de compra (e a de cada cliente numa campanha) não duplica
    )
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    kind: Mapped[str] = text(10)
    dedupe_key: Mapped[str] = text(40)  # "c<compra>" ou "p<campanha>:<telefone>"
    checkout_id: Mapped[int | None] = fk("checkouts.id", null=True)
    campaign_id: Mapped[int | None] = fk("promo_campaigns.id", null=True)
    phone: Mapped[str] = text(15)
    name: Mapped[str] = text(80)
    body: Mapped[str] = long_text()
    status: Mapped[str] = text(10, default="pendente")
    attempts: Mapped[int] = qty()
    error: Mapped[str] = text(200)
    external_id: Mapped[str] = text(80)
    created_at: Mapped[datetime] = created()
    sent_at: Mapped[datetime | None] = when()


class FaqItem(Base):
    __tablename__ = "faq_items"
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    position: Mapped[int] = qty()
    question: Mapped[str] = text(160)
    answer: Mapped[str] = long_text()
    active: Mapped[bool] = flag(True)
