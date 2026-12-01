"""Pedidos do e-commerce: carrinho → reserva de estoque → pagamento (Pix manual) → entrega → devolução.

Um checkout pode ter peças de várias lojas; ele vira um pedido (Order) por loja.

Quem vende para o cliente, aos olhos dele, é sempre a Cidade Loja (a loja da plataforma): as regras de entrega, retirada,
prazo de reserva e frete, o Pix e a mensagem de WhatsApp vêm dela. O pedido de cada loja parceira existe por dentro, para
separar estoque, calcular a comissão, guardar a nota fiscal que a loja emite e fazer o repasse. Parceiros não veem dados do cliente.
"""
from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta
from typing import Callable

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core import validators as v
from ...core.db import utcnow
from ...core.errors import AppError, ConflictError, NotFoundError
from ...core.timez import local_today, to_local
from ...lib import cep as cep_lib
from ...lib import pix
from ..catalog.models import Product, ProductPhoto, ProductType, Variant
from ..catalog.service import default_location, effective_cost, effective_price, list_price, media_url, variant_label
from ..inventory import service as inv
from ..merchants import service as merchants
from ..merchants.models import Channel, Merchant, MerchantChannel, MerchantProfile
import re
from ..messaging import service as messaging
from ..payments.models import Payment, PaymentSplit
from ..system.service import emit
from .models import Checkout, Fulfillment, Order, OrderEvent, OrderItem, ReturnRequest

log = logging.getLogger("dever")

STATUS = {
    "aguardando_pagamento": "Aguardando pagamento",
    "pago": "Pagamento confirmado",
    "separando": "Separando o pedido",
    "a_caminho": "Saiu para entrega",
    "pronto_retirada": "Pronto para retirada",
    "entregue": "Entregue",
    "cancelado": "Cancelado",
    "devolvido": "Devolvido",
}
OPEN = ("aguardando_pagamento", "pago", "separando", "a_caminho", "pronto_retirada")
CLOSED = ("cancelado", "devolvido")
PERIODS = {"": "o dia todo", "manha": "de manhã", "tarde": "à tarde", "noite": "à noite"}
REGRET_DAYS = 7
ONLINE = inv.ONLINE


def is_platform(session: Session, merchant_id: int) -> bool:
    return bool(session.scalar(sa.select(Merchant.is_platform_owner).where(Merchant.id == merchant_id)))


def scope(session: Session, merchant_id: int):
    """Quais pedidos essa loja enxerga: a plataforma enxerga todos (ela separa e entrega); uma loja parceira, só os seus."""
    return sa.true() if is_platform(session, merchant_id) else Order.merchant_id == merchant_id


def steps(delivery: str) -> list[str]:
    last = "pronto_retirada" if delivery == "retirada" else "a_caminho"
    return ["aguardando_pagamento", "pago", "separando", last, "entregue"]


def add_event(session: Session, order: Order, status: str, actor: str = "loja", note: str = "") -> None:
    session.add(OrderEvent(order_id=order.id, merchant_id=order.merchant_id, status=status, actor=actor, note=note[:300]))


def eta_text(d, period: str) -> str:
    """'quinta, 26/11, à tarde' (vazio se a loja ainda não informou)."""
    if not d:
        return ""
    wd = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"][d.weekday()]
    return f"{wd}, {d.strftime('%d/%m')}" + (f", {PERIODS.get(period, '')}" if period else "")


# ------------------------------------------------------------------ carrinho (conferência de estoque sem reservar)
def check_cart(session: Session, lines: list[dict]) -> dict:
    """Devolve o carrinho com preço e estoque atuais, para a tela mostrar avisos antes de finalizar."""
    out, subtotal = [], 0
    merged: dict[int, int] = {}
    for ln in lines:
        merged[ln["variant_id"]] = merged.get(ln["variant_id"], 0) + ln["qty"]
    for vid, qty in merged.items():
        row = session.execute(
            sa.select(Variant, Product, ProductType, Merchant.status).join(Product, Product.id == Variant.product_id).join(ProductType, ProductType.id == Product.type_id)
            .join(Merchant, Merchant.id == Variant.merchant_id).where(Variant.id == vid)
        ).first()
        if row is None or not row[0].active or not row[1].active or not row[1].published_online or row[3] != "active":
            out.append({"variant_id": vid, "ok": False, "problem": "Esse produto não está mais disponível.", "qty": qty})
            continue
        var, p, t, _ = row
        on_hand, reserved = inv.level_of(inv.levels(session, None, [vid]), vid, ONLINE)
        avail = max(0, on_hand - reserved)
        price = effective_price(p, var)
        photo = session.scalar(sa.select(ProductPhoto.main_path).where(ProductPhoto.product_id == p.id).order_by(ProductPhoto.position, ProductPhoto.id).limit(1)) or ""
        item = {"variant_id": vid, "product_id": p.id, "name": p.name, "label": variant_label(var), "option_name": t.label1, "photo": media_url(photo), "unit_price_cents": price, "compare_at_cents": list_price(p, var), "available": avail, "qty": min(qty, avail) if avail else qty, "ok": avail >= qty}
        if avail < qty:
            item["problem"] = "Esse produto acabou." if avail == 0 else f"Só restam {avail} peça(s)."
        else:
            subtotal += price * qty
        out.append(item)
    saved = sum((i["compare_at_cents"] - i["unit_price_cents"]) * i["qty"] for i in out if i["ok"] and i.get("compare_at_cents"))
    return {"lines": out, "subtotal_cents": subtotal, "savings_cents": saved, "ok": bool(out) and all(i["ok"] for i in out)}


# ------------------------------------------------------------------ criar o pedido
def _profile(session: Session, merchant_id: int) -> MerchantProfile:
    return session.get(MerchantProfile, merchant_id)


def create_checkout(session: Session, lines: list[dict], cust: dict, *, cep_lookup: Callable = cep_lib.lookup, pix_gateway: Callable | None = None) -> dict:
    merged: dict[int, int] = {}
    for ln in lines:
        merged[ln["variant_id"]] = merged.get(ln["variant_id"], 0) + ln["qty"]
    if not merged:
        raise AppError("Sua sacola está vazia.", 422)

    rows = []
    for vid, qty in merged.items():
        row = session.execute(
            sa.select(Variant, Product, ProductType).join(Product, Product.id == Variant.product_id).join(ProductType, ProductType.id == Product.type_id).where(Variant.id == vid)
        ).first()
        if row is None or not row[0].active or not row[1].active or not row[1].published_online:
            raise ConflictError("Um dos produtos da sacola não está mais disponível.")
        m = session.get(Merchant, row[1].merchant_id)
        if m.status != "active":
            raise ConflictError("Um dos produtos da sacola não está mais disponível.")
        rows.append((*row, qty))
    merchant_ids = sorted({p.merchant_id for _, p, _, _ in rows})
    owner = merchants.default_merchant(session)
    oprof = _profile(session, owner.id)  # as regras de entrega, retirada, frete e reserva são sempre as da Cidade Loja

    # --- cliente
    name = v.clean_person(cust["name"])
    phone = v.digits(cust["phone"])
    if phone.startswith("55") and len(phone) > 11:
        phone = phone[2:]
    delivery = cust.get("delivery", "entrega")
    if len(name) < 2 or " " not in name:
        raise AppError("Informe seu nome e sobrenome.", 422)
    if not v.valid_phone(phone):
        raise AppError("WhatsApp inválido. Digite o DDD e o número, por exemplo (15) 99999-1234.", 422)
    if delivery not in ("entrega", "retirada"):
        raise AppError("Escolha entrega ou retirada.", 422)
    if delivery == "retirada" and not oprof.pickup_enabled:
        raise AppError("A retirada na loja não está disponível para esse pedido. Escolha entrega.", 422)
    addr = {"cep": "", "street": "", "number": "", "neighborhood": "", "complement": "", "city": "", "uf": ""}
    checked = True
    if delivery == "entrega":
        cep = cep_lib.digits(cust.get("cep", ""))
        if len(cep) != 8:
            raise AppError("Informe o CEP com 8 números.", 422)
        found = cep_lookup(cep)
        if found is False:
            raise AppError("Não encontramos esse CEP. Confira os números.", 422)
        if found and oprof.delivery_city_only and oprof.city and not cep_lib.same_city(found["city"], oprof.city):
            raise AppError(f"Por enquanto a loja entrega só em {oprof.city}. Esse CEP é de {found['city']}.", 422)
        street, hood = v.clean_text(cust.get("street"), 100), v.clean_text(cust.get("neighborhood"), 60)
        if len(street) < 3 or len(hood) < 2:
            raise AppError("Preencha rua e bairro para a entrega.", 422)
        if not v.valid_house_number(cust.get("number", "")):
            raise AppError("Informe o número da casa (só números, ou S/N se não tiver).", 422)
        checked = bool(found)
        addr = {"cep": cep, "street": street, "number": cust["number"].strip().upper()[:10], "neighborhood": hood, "complement": v.clean_text(cust.get("complement"), 60), "city": (found or {}).get("city", ""), "uf": (found or {}).get("uf", "")}

    now = utcnow()
    ck = Checkout(token=secrets.token_urlsafe(12), customer_name=name, customer_phone="55" + phone, delivery=delivery, cep_checked=checked, **addr)
    session.add(ck)
    session.flush()

    online = session.scalar(sa.select(Channel).where(Channel.code == ONLINE))
    expiry_hours = oprof.reserve_hours
    ttl = timedelta(hours=expiry_hours) if expiry_hours > 0 else None
    # O frete é da Cidade Loja e cobrado uma vez só, mesmo que a sacola tenha peças de várias lojas.
    # Ele fica no pedido da própria Cidade Loja, se houver, e no total do checkout; a comissão incide só sobre as peças.
    ship_total = oprof.delivery_fee_cents if delivery == "entrega" else 0
    total_sub = 0
    orders: list[Order] = []
    for mid in merchant_ids:
        mine = [r for r in rows if r[1].merchant_id == mid]
        sub = sum(effective_price(p, var) * qty for var, p, _, qty in mine)
        ship = ship_total if mid == owner.id else 0
        mc = session.get(MerchantChannel, (mid, online.id))
        bps = mc.commission_bps if mc else 0
        fee = sub * bps // 10000
        # número do pedido: sequência única na plataforma toda, para o painel da Cidade Loja não ter dois pedidos "#3"
        no = int(session.scalar(sa.select(sa.func.coalesce(sa.func.max(Order.order_no), 0)))) + 1
        o = Order(merchant_id=mid, checkout_id=ck.id, channel_id=online.id, delivery=delivery, order_no=no, subtotal_cents=sub, shipping_cents=ship, total_cents=sub + ship, commission_bps=bps, platform_fee_cents=fee, merchant_net_cents=sub + ship - fee)
        session.add(o)
        session.flush()
        for var, p, t, qty in mine:
            try:
                res = inv.reserve(session, mid, var.id, ONLINE, qty, ref_type="checkout", ref_id=ck.id, ttl=ttl, now=now)
            except inv.InsufficientStock:
                left = max(0, sum(a - b for a, b in [inv.level_of(inv.levels(session, mid, [var.id]), var.id, ONLINE)]))
                session.rollback()
                raise ConflictError(f"{p.name} ({variant_label(var)}): " + ("acabou agora há pouco." if left == 0 else f"só restam {left} peça(s)."))
            photo = session.scalar(sa.select(ProductPhoto.main_path).where(ProductPhoto.product_id == p.id).order_by(ProductPhoto.position, ProductPhoto.id).limit(1)) or ""
            session.add(OrderItem(order_id=o.id, merchant_id=mid, variant_id=var.id, reservation_id=res.id, sku=var.sku, product_name=p.name, option_label=variant_label(var), option_name=t.label1, photo=photo, qty=qty, unit_price_cents=effective_price(p, var), unit_cost_cents=effective_cost(p, var)))
        add_event(session, o, "aguardando_pagamento", "cliente", "Pedido feito. Peças reservadas.")
        session.add(Fulfillment(order_id=o.id, merchant_id=mid))
        emit(session, merchant_id=mid, aggregate_type="order", aggregate_id=o.id, event_type="order.created", payload={"order_id": o.id, "order_no": no, "total_cents": o.total_cents})
        total_sub += sub
        orders.append(o)
    ck.subtotal_cents, ck.shipping_cents, ck.total_cents = total_sub, ship_total, total_sub + ship_total
    ck.expires_at = (now + timedelta(hours=expiry_hours)) if expiry_hours else None
    code, provider, ref = "", "manual_pix", ""
    if pix_gateway:  # Asaas ligado: o Pix já nasce com confirmação automática. Se der erro, segue com o Pix manual.
        try:
            res = pix_gateway(ck.total_cents, f"Pedido {ck.id}", int(ttl.total_seconds()) if ttl else None)
            code, provider, ref = res["payload"], "asaas", res["id"]
        except Exception as exc:  # noqa: BLE001  (o cliente não pode ficar sem Pix por causa do Asaas)
            log.warning("Asaas indisponível, usando Pix manual: %s", exc)
    if not code and oprof.pix_key:
        try:
            code = pix.payload(oprof.pix_key, oprof.pix_name or oprof.store_name, oprof.city, ck.total_cents, f"PED{ck.id}")
        except ValueError:
            code = ""
    session.add(Payment(checkout_id=ck.id, provider=provider, provider_ref=ref, amount_cents=ck.total_cents, status="pending", pix_payload=code))
    session.flush()
    messaging.queue_purchase(session, ck, orders, opt_in=bool(cust.get("marketing_opt_in")))
    return {"token": ck.token, "orders": [o.order_no for o in orders]}


# ------------------------------------------------------------------ leitura
def _checkout_by_token(session: Session, token: str) -> Checkout:
    ck = session.scalar(sa.select(Checkout).where(Checkout.token == token))
    if ck is None:
        raise NotFoundError("Pedido não encontrado.")
    return ck


def can_request_return(o: Order, events: list[OrderEvent], has_return: bool) -> tuple[bool, str]:
    """Direito de arrependimento (CDC art. 49): 7 dias depois de receber; antes de receber o cliente também pode desistir."""
    if o.status in ("aguardando_pagamento", *CLOSED):
        return False, ""
    if has_return:
        return False, "Você já pediu a devolução. A loja vai falar com você."
    if o.status == "entregue":
        done = next((e.created_at for e in reversed(events) if e.status == "entregue"), None)
        if done and utcnow() > done + timedelta(days=REGRET_DAYS):
            return False, f"O prazo de {REGRET_DAYS} dias depois do recebimento já passou. Fale com a loja pelo WhatsApp."
    return True, ""


def _order_dict(session: Session, o: Order, *, admin: bool = False) -> dict:
    items = list(session.scalars(sa.select(OrderItem).where(OrderItem.order_id == o.id).order_by(OrderItem.id)))
    events = list(session.scalars(sa.select(OrderEvent).where(OrderEvent.order_id == o.id).order_by(OrderEvent.id)))
    ful = session.scalar(sa.select(Fulfillment).where(Fulfillment.order_id == o.id))
    ret = session.scalar(sa.select(ReturnRequest).where(ReturnRequest.order_id == o.id))
    pid = {a: b for a, b in session.execute(sa.select(Variant.id, Variant.product_id).where(Variant.id.in_([i.variant_id for i in items])))} if items else {}
    ok, why = can_request_return(o, events, ret is not None)
    done_at = {}
    for e in events:
        if e.actor != "cliente" or e.status == "aguardando_pagamento":
            done_at.setdefault(e.status, e.created_at.isoformat())
    d = {
        "id": o.id, "order_no": o.order_no, "status": o.status, "status_name": STATUS[o.status], "delivery": o.delivery, "steps": steps(o.delivery),
        "subtotal_cents": o.subtotal_cents, "shipping_cents": o.shipping_cents, "total_cents": o.total_cents,
        "created_at": o.created_at.isoformat(), "paid_at": o.paid_at.isoformat() if o.paid_at else None, "paid_reported": o.paid_reported_at is not None,
        "items": [{"id": i.id, "product_id": pid.get(i.variant_id), "name": i.product_name, "label": i.option_label, "option_name": i.option_name, "qty": i.qty, "unit_price_cents": i.unit_price_cents, "photo": media_url(i.photo), "sku": i.sku} for i in items],
        "events": [{"status": e.status, "status_name": STATUS.get(e.status, e.status), "actor": e.actor, "note": e.note, "at": e.created_at.isoformat()} for e in events],
        "done_at": done_at, "courier": ful.courier if ful else "", "eta_date": ful.eta_date.isoformat() if ful and ful.eta_date else "", "eta_period": ful.eta_period if ful else "",
        "eta": eta_text(ful.eta_date, ful.eta_period) if ful else "", "note": ful.note if ful else "",
        "can_return": ok, "return_blocked_reason": why, "return_requested": ret is not None, "return_reason": ret.reason if ret else "", "return_status": ret.status if ret else "",
        "version": f"{o.status}:{len(events)}",
        "invoice": {"number": o.invoice_number, "key": o.invoice_key, "at": o.invoice_at.isoformat() if o.invoice_at else None} if o.invoice_number else None,
    }
    if admin:
        d["commission_bps"], d["platform_fee_cents"], d["merchant_net_cents"] = o.commission_bps, o.platform_fee_cents, o.merchant_net_cents
        d["profit_cents"] = sum((i.unit_price_cents - i.unit_cost_cents) * i.qty for i in items)
        d["is_partner"] = not is_platform(session, o.merchant_id)
        d["merchant_id"] = o.merchant_id
        d["merchant_name"] = session.scalar(sa.select(MerchantProfile.store_name).where(MerchantProfile.merchant_id == o.merchant_id)) or ""
        d["picked_up_at"] = o.picked_up_at.isoformat() if o.picked_up_at else None
    return d


def tracking(session: Session, token: str) -> dict:
    ck = _checkout_by_token(session, token)
    orders = list(session.scalars(sa.select(Order).where(Order.checkout_id == ck.id).order_by(Order.id)))
    owner = merchants.default_merchant(session)
    prof = merchants.profile_dict(session, owner.id, admin=False)
    pay = session.scalar(sa.select(Payment).where(Payment.checkout_id == ck.id))
    waiting = any(o.status == "aguardando_pagamento" for o in orders)
    code, qr = (pay.pix_payload, pix.qr_svg(pay.pix_payload)) if pay and pay.pix_payload and waiting else ("", "")
    return {
        "token": ck.token, "status": ck.status, "customer": {"name": ck.customer_name, "phone": ck.customer_phone}, "delivery": ck.delivery,
        "address": {"cep": ck.cep, "street": ck.street, "number": ck.number, "complement": ck.complement, "neighborhood": ck.neighborhood, "city": ck.city, "uf": ck.uf},
        "subtotal_cents": ck.subtotal_cents, "shipping_cents": ck.shipping_cents, "total_cents": ck.total_cents,
        "orders": [_order_dict(session, o) for o in orders], "store": prof,
        "pix": {"configured": bool(code) or not waiting, "code": code, "qr_svg": qr}, "reserve_hours": prof["reserve_hours"], "regret_days": REGRET_DAYS,
        "marketing_opt_in": messaging.checkout_consent(session, ck),
        "version": ":".join(f"{o.status}:{o.updated_at.timestamp():.0f}" for o in orders) + f":{int(bool(ck.paid_reported_at))}",
    }


def tracking_state(session: Session, token: str) -> dict:
    ck = _checkout_by_token(session, token)
    orders = list(session.scalars(sa.select(Order).where(Order.checkout_id == ck.id).order_by(Order.id)))
    n = session.scalar(sa.select(sa.func.count(OrderEvent.id)).where(OrderEvent.order_id.in_([o.id for o in orders]))) or 0
    return {"v": ":".join(o.status for o in orders) + f":{n}"}


# ------------------------------------------------------------------ ações do cliente
def report_paid(session: Session, token: str) -> dict:
    ck = _checkout_by_token(session, token)
    orders = [o for o in session.scalars(sa.select(Order).where(Order.checkout_id == ck.id)) if o.status == "aguardando_pagamento"]
    if not orders:
        return {"ok": True}
    now = utcnow()
    if ck.paid_reported_at is None:
        ck.paid_reported_at = now
    pay = session.scalar(sa.select(Payment).where(Payment.checkout_id == ck.id))
    if pay and pay.status == "pending":
        pay.status = "reported"
    for o in orders:
        if o.paid_reported_at is None:
            o.paid_reported_at = now
            add_event(session, o, "aguardando_pagamento", "cliente", "Cliente avisou que pagou. A loja vai conferir.")
        # a loja precisa conferir: a reserva não vence mais sozinha
        for it in session.scalars(sa.select(OrderItem).where(OrderItem.order_id == o.id)):
            r = it.reservation_id and session.get(inv.StockReservation, it.reservation_id)
            if r and r.status == "active":
                r.expires_at = None
    ck.expires_at = None
    return {"ok": True}


def request_return(session: Session, token: str, order_no: int | None, reason: str) -> dict:
    ck = _checkout_by_token(session, token)
    orders = list(session.scalars(sa.select(Order).where(Order.checkout_id == ck.id).order_by(Order.id)))
    o = next((x for x in orders if order_no is None or x.order_no == order_no), None)
    if o is None:
        raise NotFoundError("Pedido não encontrado.")
    events = list(session.scalars(sa.select(OrderEvent).where(OrderEvent.order_id == o.id).order_by(OrderEvent.id)))
    ret = session.scalar(sa.select(ReturnRequest).where(ReturnRequest.order_id == o.id))
    ok, why = can_request_return(o, events, ret is not None)
    if not ok:
        raise AppError(why or "Esse pedido ainda não pode ter devolução.", 409)
    reason = v.clean_text(reason, 300)
    session.add(ReturnRequest(order_id=o.id, merchant_id=o.merchant_id, reason=reason))
    add_event(session, o, o.status, "cliente", "Cliente pediu a devolução (direito de arrependimento)." + (f" Motivo: {reason}" if reason else ""))
    return {"ok": True}


# ------------------------------------------------------------------ painel da loja
def _own(session: Session, merchant_id: int, order_id: int) -> Order:
    o = session.get(Order, order_id)
    if o is None or (o.merchant_id != merchant_id and not is_platform(session, merchant_id)):
        raise NotFoundError("Pedido não encontrado.")
    return o


def _sync_checkout(session: Session, o: Order) -> None:
    ck = session.get(Checkout, o.checkout_id)
    sts = [x.status for x in session.scalars(sa.select(Order).where(Order.checkout_id == ck.id))]
    if all(s in CLOSED for s in sts):
        ck.status = "cancelado"
    elif all(s not in ("aguardando_pagamento",) for s in sts):
        ck.status = "pago"


def list_orders(session: Session, merchant_id: int, status: str = "abertos", limit: int = 50, offset: int = 0) -> dict:
    sc = scope(session, merchant_id)
    q = sa.select(Order).where(sc).order_by(Order.id.desc())
    if status == "abertos":
        q = q.where(Order.status.in_(OPEN))
    elif status == "encerrados":
        q = q.where(Order.status.in_(CLOSED))
    elif status in STATUS:
        q = q.where(Order.status == status)
    total = session.scalar(sa.select(sa.func.count()).select_from(q.order_by(None).subquery())) or 0
    orders = list(session.scalars(q.limit(max(1, min(limit, 500))).offset(max(0, offset))))
    cks = {c.id: c for c in session.scalars(sa.select(Checkout).where(Checkout.id.in_([o.checkout_id for o in orders])))} if orders else {}
    counts = dict(session.execute(sa.select(Order.status, sa.func.count()).where(sc).group_by(Order.status)).all())
    owner_id = merchants.default_merchant(session).id
    names = dict(session.execute(sa.select(MerchantProfile.merchant_id, MerchantProfile.store_name)).all())
    items = []
    for o in orders:
        ck = cks[o.checkout_id]
        n = session.scalar(sa.select(sa.func.coalesce(sa.func.sum(OrderItem.qty), 0)).where(OrderItem.order_id == o.id))
        items.append({"id": o.id, "order_no": o.order_no, "status": o.status, "status_name": STATUS[o.status], "delivery": o.delivery, "customer_name": ck.customer_name, "customer_phone": ck.customer_phone,
                      "total_cents": o.total_cents, "pieces": int(n), "created_at": o.created_at.isoformat(), "paid_reported": o.paid_reported_at is not None and o.status == "aguardando_pagamento",
                      "is_partner": o.merchant_id != owner_id, "merchant_name": names.get(o.merchant_id, "") if o.merchant_id != owner_id else ""})
    return {"items": items, "total": int(total), "counts": {"abertos": sum(counts.get(s, 0) for s in OPEN), "aguardando_pagamento": counts.get("aguardando_pagamento", 0), "entregue": counts.get("entregue", 0),
                                         "encerrados": sum(counts.get(s, 0) for s in CLOSED), "todos": sum(counts.values())}}


def get_order(session: Session, merchant_id: int, order_id: int) -> dict:
    o = _own(session, merchant_id, order_id)
    ck = session.get(Checkout, o.checkout_id)
    d = _order_dict(session, o, admin=True)
    d["customer"] = {"name": ck.customer_name, "phone": ck.customer_phone}
    d["address"] = {"cep": ck.cep, "street": ck.street, "number": ck.number, "complement": ck.complement, "neighborhood": ck.neighborhood, "city": ck.city, "uf": ck.uf, "checked": ck.cep_checked}
    d["next_label"] = _next_label(o)
    return d


def _next_label(o: Order) -> str | None:
    return {"pago": "Começar a separar", "separando": "Pronto para retirada" if o.delivery == "retirada" else "Saiu para entrega", "a_caminho": "Marcar como entregue", "pronto_retirada": "Marcar como retirado"}.get(o.status)


def confirm_payment(session: Session, merchant_id: int, user_id: int | None, order_id: int, actor: str = "loja") -> dict:
    o = _own(session, merchant_id, order_id)
    if o.status != "aguardando_pagamento":
        raise ConflictError("Esse pedido não está aguardando pagamento.")
    now = utcnow()
    for it in session.scalars(sa.select(OrderItem).where(OrderItem.order_id == o.id)):
        inv.commit_reservation(session, it.reservation_id, now=now, unit_price_cents=it.unit_price_cents, unit_cost_cents=it.unit_cost_cents)
    o.status, o.paid_at = "pago", now
    add_event(session, o, "pago", actor, "Pagamento conferido pela loja.")
    pay = session.scalar(sa.select(Payment).where(Payment.checkout_id == o.checkout_id))
    if pay:
        if not session.scalar(sa.select(PaymentSplit.id).where(PaymentSplit.payment_id == pay.id, PaymentSplit.order_id == o.id)):
            session.add(PaymentSplit(payment_id=pay.id, order_id=o.id, merchant_id=o.merchant_id, gross_cents=o.total_cents, fee_cents=o.platform_fee_cents, net_cents=o.merchant_net_cents, status="pending"))
        pend = session.scalar(sa.select(sa.func.count(Order.id)).where(Order.checkout_id == o.checkout_id, Order.status == "aguardando_pagamento", Order.id != o.id))
        if not pend:
            pay.status, pay.confirmed_at, pay.confirmed_by_user_id = "confirmed", now, user_id
    session.flush()
    _sync_checkout(session, o)
    emit(session, merchant_id=o.merchant_id, aggregate_type="order", aggregate_id=o.id, event_type="order.paid", payload={"order_id": o.id, "total_cents": o.total_cents})
    return get_order(session, merchant_id, o.id)


def advance(session: Session, merchant_id: int, order_id: int, actor: str = "loja") -> dict:
    o = _own(session, merchant_id, order_id)
    order = steps(o.delivery)
    if o.status not in order or o.status in ("aguardando_pagamento", "entregue"):
        raise ConflictError("Não há próxima etapa para esse pedido.")
    if o.status == "separando" and o.picked_up_at is None and not is_platform(session, o.merchant_id):
        raise ConflictError("Primeiro retire as peças na loja parceira (tela Retirar nas lojas) e marque como retiradas.")
    o.status = order[order.index(o.status) + 1]
    if o.status == "entregue":
        o.delivered_at = utcnow()
    add_event(session, o, o.status, actor)
    return get_order(session, merchant_id, o.id)


def cancel(session: Session, merchant_id: int, order_id: int, actor: str = "loja", note: str = "") -> dict:
    """Antes de pagar: solta a reserva. Depois de pagar: a peça volta ao estoque do e-commerce (devolvido se já foi entregue)."""
    o = _own(session, merchant_id, order_id)
    _cancel(session, o, actor, note)
    return get_order(session, merchant_id, o.id)


def _cancel(session: Session, o: Order, actor: str, note: str) -> None:
    if o.status in CLOSED:
        raise ConflictError("Esse pedido já foi encerrado.")
    items = list(session.scalars(sa.select(OrderItem).where(OrderItem.order_id == o.id)))
    if o.status == "aguardando_pagamento":
        for it in items:
            r = it.reservation_id and session.get(inv.StockReservation, it.reservation_id)
            if r and r.status == "active":
                inv.release_reservation(session, r.id)
        final = "cancelado"
    else:
        loc = default_location(session, o.merchant_id)
        for it in items:
            inv.give_back(session, o.merchant_id, it.variant_id, loc.id, ONLINE, it.qty, ref_type="order_item", ref_id=it.id, idempotency_key=f"order_item:{it.id}:return", unit_price_cents=it.unit_price_cents, unit_cost_cents=it.unit_cost_cents, note=f"Pedido #{o.order_no}")
        final = "devolvido" if o.status == "entregue" else "cancelado"
        split = session.scalar(sa.select(PaymentSplit).where(PaymentSplit.order_id == o.id))
        if split:
            split.status = "refunded"
    o.status = final
    add_event(session, o, final, actor, note)
    ret = session.scalar(sa.select(ReturnRequest).where(ReturnRequest.order_id == o.id))
    if ret and ret.status == "requested":
        ret.status, ret.resolved_at = "refunded", utcnow()
    session.flush()
    _sync_checkout(session, o)
    emit(session, merchant_id=o.merchant_id, aggregate_type="order", aggregate_id=o.id, event_type="order.cancelled", payload={"order_id": o.id, "final": final})


def reject_return(session: Session, merchant_id: int, order_id: int, note: str) -> dict:
    o = _own(session, merchant_id, order_id)
    ret = session.scalar(sa.select(ReturnRequest).where(ReturnRequest.order_id == o.id))
    if ret is None or ret.status != "requested":
        raise ConflictError("Não há pedido de devolução aberto.")
    ret.status, ret.resolved_at = "rejected", utcnow()
    add_event(session, o, o.status, "loja", "Devolução não aceita." + (f" {v.clean_text(note, 200)}" if note else ""))
    return get_order(session, merchant_id, o.id)


def set_delivery_info(session: Session, merchant_id: int, order_id: int, courier: str, eta_date: str, eta_period: str, note: str, actor: str = "loja") -> dict:
    o = _own(session, merchant_id, order_id)
    if o.status in CLOSED:
        raise ConflictError("Esse pedido já foi encerrado.")
    courier, note = v.clean_text(courier, 60), v.clean_text(note, 240)
    eta_period = eta_period if eta_period in PERIODS else ""
    d = None
    if eta_date:
        try:
            d = datetime.strptime(eta_date, "%Y-%m-%d").date()
        except ValueError:
            raise AppError("Data de previsão inválida.", 422)
    else:
        eta_period = ""
    f = session.scalar(sa.select(Fulfillment).where(Fulfillment.order_id == o.id))
    if f is None:
        f = Fulfillment(order_id=o.id, merchant_id=o.merchant_id)
        session.add(f)
        session.flush()
    changed = (courier, d, eta_period, note) != (f.courier, f.eta_date, f.eta_period, f.note)
    if changed:
        bits = []
        if d and (d, eta_period) != (f.eta_date, f.eta_period):
            bits.append(("Previsão de entrega: " if o.delivery == "entrega" else "Previsão para retirada: ") + eta_text(d, eta_period))
        if courier and courier != f.courier:
            bits.append(f"Quem entrega: {courier.split()[0]}")
        if note and note != f.note:
            bits.append(note)
        f.courier, f.eta_date, f.eta_period, f.note = courier, d, eta_period, note
        add_event(session, o, o.status, actor, ". ".join(bits) if bits else "Dados da entrega atualizados.")
    return get_order(session, merchant_id, o.id)


def deliveries(session: Session, merchant_id: int) -> dict:
    """Quadro de entregas: o que separar, o que está na rua e o que foi entregue na semana."""
    today = local_today()
    week_ago = utcnow() - timedelta(days=7)
    sc = scope(session, merchant_id)
    rows = list(session.scalars(
        sa.select(Order).where(sc, sa.or_(Order.status.in_(("pago", "separando", "a_caminho", "pronto_retirada")), sa.and_(Order.status == "entregue", Order.created_at > week_ago))).order_by(Order.id)
    ))
    pending = session.scalar(sa.select(sa.func.count(Order.id)).where(sc, Order.status == "aguardando_pagamento")) or 0
    out = []
    for o in rows:
        d = get_order(session, merchant_id, o.id)
        d["today"] = d["eta_date"] == today.isoformat()
        d["late"] = bool(d["eta_date"]) and d["eta_date"] < today.isoformat() and o.status != "entregue"
        out.append(d)
    key = lambda o: (o["eta_date"] or "9999", o["id"])
    return {
        "today": today.isoformat(), "pending_payment": int(pending),
        "columns": [
            {"key": "separar", "title": "Para separar", "hint": "Pagamento confirmado. Separe as peças.", "orders": sorted([o for o in out if o["status"] in ("pago", "separando")], key=key)},
            {"key": "rota", "title": "Saiu ou pronto", "hint": "A caminho do cliente ou esperando retirada.", "orders": sorted([o for o in out if o["status"] in ("a_caminho", "pronto_retirada")], key=key)},
            {"key": "feito", "title": "Entregues (7 dias)", "hint": "", "orders": sorted([o for o in out if o["status"] == "entregue"], key=lambda o: -o["id"])},
        ],
    }


# ------------------------------------------------------------------ nota fiscal
def nfe_key_ok(key: str) -> bool:
    """Chave de acesso da NF-e: 44 números; o último é o dígito verificador (módulo 11, pesos de 2 a 9 da direita para a esquerda)."""
    if not re.fullmatch(r"\d{44}", key):
        return False
    total, w = 0, 2
    for ch in reversed(key[:43]):
        total += int(ch) * w
        w = 2 if w == 9 else w + 1
    rest = total % 11
    return int(key[43]) == (0 if rest in (0, 1) else 11 - rest)


def set_invoice(session: Session, merchant_id: int, order_id: int, number: str, key: str) -> dict:
    """Guarda a nota fiscal do pedido. Quem emite é a loja que vendeu a peça (com o CNPJ dela); aqui só ficam o número e a chave,
    para o cliente consultar. Com a chave de 44 números, conferimos o dígito verificador e o CNPJ da loja, e o número sai da própria chave."""
    o = _own(session, merchant_id, order_id)
    if o.paid_at is None or o.status in CLOSED:
        raise ConflictError("A nota fiscal só pode ser informada depois que o pagamento é confirmado, e em pedido que não foi cancelado.")
    key = re.sub(r"\D", "", key or "")
    number = re.sub(r"\D", "", number or "")
    if key:
        if not nfe_key_ok(key):
            raise AppError("A chave de acesso não confere. Ela tem 44 números; confira se digitou todos.", 422)
        m = session.get(Merchant, o.merchant_id)
        if m.doc_type == "CNPJ" and m.doc and key[6:20] != m.doc:
            raise AppError("Essa chave é de uma nota emitida por outro CNPJ, não o da loja que vendeu essa peça.", 422)
        number = str(int(key[25:34]))
    if not number or len(number) > 9 or int(number) == 0:
        raise AppError("Informe o número da nota fiscal (até 9 números) ou a chave de acesso de 44 números.", 422)
    o.invoice_number, o.invoice_key, o.invoice_at = str(int(number)), key, utcnow()
    add_event(session, o, o.status, "loja", "Nota fiscal emitida. O número e a chave estão no seu pedido.")
    return get_order(session, merchant_id, o.id) if is_platform(session, merchant_id) else {"ok": True, "invoice_number": o.invoice_number, "invoice_key": o.invoice_key}


# ------------------------------------------------------------------ retirada das peças nas lojas parceiras
def mark_picked_up(session: Session, merchant_id: int, order_id: int) -> dict:
    o = _own(session, merchant_id, order_id)
    if is_platform(session, o.merchant_id):
        raise ConflictError("Esse pedido é da própria Cidade Loja. Não há o que retirar em outra loja.")
    if o.status not in ("pago", "separando"):
        raise ConflictError("Só dá para retirar as peças de um pedido com pagamento confirmado que ainda não saiu para entrega.")
    if o.picked_up_at is None:
        o.picked_up_at = utcnow()
    return get_order(session, merchant_id, o.id)


def pickups(session: Session, merchant_id: int) -> dict:
    """O que buscar em cada loja parceira: pedidos pagos que ainda não tiveram as peças retiradas. Sem dados do cliente."""
    if not is_platform(session, merchant_id):
        raise NotFoundError("Tela não encontrada.")
    owner_id = merchants.default_merchant(session).id
    rows = list(session.scalars(sa.select(Order).where(Order.merchant_id != owner_id, Order.status.in_(("pago", "separando")), Order.picked_up_at.is_(None)).order_by(Order.paid_at, Order.id)))
    stores: dict[int, dict] = {}
    for o in rows:
        st = stores.get(o.merchant_id)
        if st is None:
            p = session.get(MerchantProfile, o.merchant_id)
            st = stores[o.merchant_id] = {"merchant_id": o.merchant_id, "name": p.store_name, "address": p.address, "whatsapp": p.whatsapp, "hours": p.hours, "orders": [], "pieces": 0}
        items = list(session.scalars(sa.select(OrderItem).where(OrderItem.order_id == o.id).order_by(OrderItem.id)))
        n = sum(i.qty for i in items)
        st["pieces"] += n
        st["orders"].append({"id": o.id, "order_no": o.order_no, "paid_at": o.paid_at.isoformat() if o.paid_at else None, "pieces": n, "delivery": o.delivery,
                             "items": [{"name": i.product_name, "label": i.option_label, "option_name": i.option_name, "qty": i.qty, "sku": i.sku, "photo": media_url(i.photo)} for i in items]})
    out = sorted(stores.values(), key=lambda x: x["name"].lower())
    return {"stores": out, "orders": len(rows), "pieces": sum(s["pieces"] for s in out)}


# ------------------------------------------------------------------ tarefa agendada
def expire_unpaid(session: Session, now: datetime | None = None) -> int:
    """Cancela pedidos que ninguém pagou dentro do prazo (e em que o cliente não avisou que pagou). Devolve quantos."""
    now = now or utcnow()
    cks = list(session.scalars(sa.select(Checkout).where(Checkout.status == "aguardando_pagamento", Checkout.paid_reported_at.is_(None), Checkout.expires_at.is_not(None), Checkout.expires_at <= now)))
    n = 0
    for ck in cks:
        for o in session.scalars(sa.select(Order).where(Order.checkout_id == ck.id, Order.status == "aguardando_pagamento")):
            _cancel(session, o, "sistema", "O prazo para pagar acabou. As peças voltaram para o estoque.")
            n += 1
        ck.status = "expirado"
    return n
