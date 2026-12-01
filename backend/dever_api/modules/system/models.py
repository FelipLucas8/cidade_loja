"""Peças de infraestrutura: eventos para outros sistemas, auditoria e configurações da plataforma."""
from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from ...core.columns import created, fk, long_text, pk, text, when
from ...core.db import Base


class OutboxEvent(Base):
    """Caixa de saída. Cada mudança importante grava um evento na mesma transação da mudança.

    Hoje ninguém lê. Quando o estoque virar um sistema separado (ou houver PDV/ERP do comerciante),
    um processo lê esta tabela e publica os eventos, sem risco de perder ou duplicar aviso.
    """

    __tablename__ = "outbox_events"
    __table_args__ = (sa.Index("ix_outbox_events_unpublished", "published_at", "id"),)
    id: Mapped[int] = pk()
    merchant_id: Mapped[int | None] = fk("merchants.id", null=True)
    aggregate_type: Mapped[str] = text(30)  # 'stock', 'order', 'payment'
    aggregate_id: Mapped[str] = text(40)
    event_type: Mapped[str] = text(60)  # 'stock.changed', 'order.paid', ...
    payload: Mapped[str] = long_text()  # JSON em texto (portátil entre os três bancos)
    created_at: Mapped[datetime] = created()
    published_at: Mapped[datetime | None] = when()


class AuditLog(Base):
    """Quem mudou o quê. Só se insere."""

    __tablename__ = "audit_log"
    __table_args__ = (sa.Index("ix_audit_log_entity", "entity", "entity_id"),)
    id: Mapped[int] = pk()
    merchant_id: Mapped[int | None] = fk("merchants.id", null=True)
    actor_user_id: Mapped[int | None] = fk("users.id", null=True)
    actor_api_key_id: Mapped[int | None] = fk("api_keys.id", null=True)
    entity: Mapped[str] = text(40)
    entity_id: Mapped[str] = text(40)
    action: Mapped[str] = text(30)
    changes: Mapped[str] = long_text()
    ip: Mapped[str] = text(45)
    created_at: Mapped[datetime] = created()


class PlatformSetting(Base):
    __tablename__ = "platform_settings"
    key: Mapped[str] = mapped_column(sa.Unicode(60), primary_key=True)
    value: Mapped[str] = mapped_column(sa.UnicodeText, nullable=False, default="")
