"""Pagamento automático: cria o Pix no Asaas e confirma o pedido quando o aviso (webhook) chega."""
from __future__ import annotations

import hmac
import json
import logging
from typing import Callable

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core.errors import AppError
from ..inventory import service as inv
from ..merchants import service as merchants
from ..orders import service as orders
from ..orders.models import Checkout, Order, OrderEvent, OrderItem
from . import asaas
from .models import Payment

log = logging.getLogger("dever")
PAID_EVENTS = ("PAYMENT_RECEIVED", "PAYMENT_CONFIRMED")


def pix_gateway(settings, http: Callable = asaas.http_request):
    """Devolve a função que cria o Pix no Asaas, ou None quando o Asaas não está configurado (Pix manual)."""
    if not asaas.ready(settings):
        return None

    def make(value_cents: int, description: str, ttl_seconds: int | None) -> dict:
        return asaas.create_pix_qr(settings, value_cents=value_cents, description=description, ttl_seconds=ttl_seconds, http=http)

    return make


def _note_once(session: Session, o: Order, note: str) -> None:
    """Grava um aviso no histórico do pedido, sem repetir se o Asaas reenviar o mesmo evento."""
    if session.scalar(sa.select(OrderEvent.id).where(OrderEvent.order_id == o.id, OrderEvent.note == note[:300])) is None:
        orders.add_event(session, o, o.status, "sistema", note)


def _reservations_active(session: Session, o: Order) -> bool:
    for it in session.scalars(sa.select(OrderItem).where(OrderItem.order_id == o.id)):
        r = it.reservation_id and session.get(inv.StockReservation, it.reservation_id)
        if not r or r.status != "active":
            return False
    return True


def handle_asaas_event(session: Session, settings, token: str, body: dict) -> dict:
    """Webhook do Asaas. Só devolve erro se o token estiver errado; qualquer outro caso responde ok,
    porque o Asaas pausa a fila de avisos quando o endereço responde com erro várias vezes."""
    if not settings.asaas_webhook_token:
        raise AppError("O pagamento automático não está ligado.", 503)
    if not hmac.compare_digest((token or "").encode(), settings.asaas_webhook_token.encode()):
        raise AppError("Não autorizado.", 401)
    event, pay_data = body.get("event"), body.get("payment") or {}
    if event not in PAID_EVENTS:
        return {"ok": True, "ignored": "evento"}
    qr_id = str(pay_data.get("pixQrCodeId") or "")
    pay = session.scalar(sa.select(Payment).where(Payment.provider == "asaas", Payment.provider_ref == qr_id)) if qr_id else None
    if pay is None:
        return {"ok": True, "ignored": "sem pedido"}  # cobrança que não é de um pedido da loja
    if not pay.raw_response:
        pay.raw_response = json.dumps(body, ensure_ascii=False)[:4000]  # guarda o primeiro aviso, para auditoria
    owner = merchants.default_merchant(session)
    ck = session.get(Checkout, pay.checkout_id)
    rows = list(session.scalars(sa.select(Order).where(Order.checkout_id == ck.id).order_by(Order.id)))
    try:
        received = round(float(pay_data.get("value")) * 100)
    except (TypeError, ValueError):
        received = -1
    if received != pay.amount_cents:
        for o in rows:
            if o.status == "aguardando_pagamento":
                _note_once(session, o, f"O Asaas avisou um pagamento de R$ {received / 100:.2f}, mas o pedido é de R$ {pay.amount_cents / 100:.2f}. Confira no banco e confirme à mão.")
        return {"ok": True, "confirmed": 0, "attention": len(rows)}
    confirmed = attention = 0
    for o in rows:
        if o.status == "aguardando_pagamento":
            if _reservations_active(session, o):
                orders.confirm_payment(session, owner.id, None, o.id, actor="asaas")
                confirmed += 1
            else:
                _note_once(session, o, "Pagamento recebido pelo Asaas depois do prazo da reserva. Confira o estoque e confirme à mão, ou devolva o dinheiro.")
                attention += 1
        elif o.status in orders.CLOSED:
            _note_once(session, o, "Pagamento recebido pelo Asaas, mas o pedido já estava cancelado. Devolva o dinheiro ao cliente.")
            attention += 1
    return {"ok": True, "confirmed": confirmed, "attention": attention}
