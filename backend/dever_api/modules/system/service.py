"""Eventos de saída (outbox) e auditoria. Chamados dentro da mesma transação da mudança."""
from __future__ import annotations

import json

from sqlalchemy.orm import Session

from .models import AuditLog, OutboxEvent


def emit(session: Session, *, merchant_id: int | None, aggregate_type: str, aggregate_id, event_type: str, payload: dict | None = None) -> OutboxEvent:
    ev = OutboxEvent(
        merchant_id=merchant_id,
        aggregate_type=aggregate_type,
        aggregate_id=str(aggregate_id),
        event_type=event_type,
        payload=json.dumps(payload or {}, ensure_ascii=False, separators=(",", ":")),
    )
    session.add(ev)
    return ev


def audit(session: Session, *, merchant_id: int | None, entity: str, entity_id, action: str, changes: dict | None = None, actor_user_id: int | None = None, ip: str = "") -> AuditLog:
    row = AuditLog(
        merchant_id=merchant_id,
        actor_user_id=actor_user_id,
        entity=entity,
        entity_id=str(entity_id),
        action=action,
        changes=json.dumps(changes or {}, ensure_ascii=False, separators=(",", ":")),
        ip=ip,
    )
    session.add(row)
    return row
