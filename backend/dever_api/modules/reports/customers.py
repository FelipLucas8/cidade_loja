"""Clientes da loja online: os pedidos agrupados pelo WhatsApp, do cliente mais "quente" ao mais frio.

Só entram pedidos com o pagamento confirmado que não foram cancelados nem devolvidos.
Vendas de balcão não têm dados do cliente, por isso não aparecem aqui.

Pontuação de 0 a 100 (quanto maior, mais quente):
  recência  até 40  — compra de hoje vale 40; cai em linha reta até 0 em 120 dias
  frequência até 30 — cada pedido vale 7,5 (conta até 4 pedidos)
  valor      até 30 — quanto o cliente gastou em relação ao que mais gastou
Quente: 60 ou mais · Morno: 30 a 59 · Frio: abaixo de 30.
"""
from __future__ import annotations

import csv
import io
from datetime import date

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core.timez import local_today, to_local
from ..messaging.models import MarketingContact
from ..orders.models import Checkout, Order
from ..orders.service import STATUS, scope

COUNTED = ("pago", "separando", "a_caminho", "pronto_retirada", "entregue")
SEGMENTS = {"quente": "Quente", "morno": "Morno", "frio": "Frio"}
SORTS = ("quentes", "gasto", "pedidos", "recente")
RECENCY_DAYS, RECENCY_POINTS, FREQ_CAP, FREQ_POINTS, VALUE_POINTS = 120, 40, 4, 30, 30


def phone_key(raw: str) -> str:
    d = "".join(ch for ch in (raw or "") if ch.isdigit())
    return d[2:] if len(d) in (12, 13) and d.startswith("55") else d


def segment_of(score: int) -> str:
    return "quente" if score >= 60 else "morno" if score >= 30 else "frio"


def _all(session: Session, merchant_id: int, today: date | None = None) -> list[dict]:
    today = today or local_today()
    rows = session.execute(
        sa.select(Order.id, Order.order_no, Order.status, Order.total_cents, Order.paid_at, Order.delivery,
                  Checkout.customer_name, Checkout.customer_phone, Checkout.neighborhood, Checkout.city)
        .join(Checkout, Checkout.id == Order.checkout_id)
        .where(scope(session, merchant_id), Order.paid_at.is_not(None), Order.status.in_(COUNTED))
        .order_by(Order.paid_at, Order.id)
    ).all()
    by: dict[str, dict] = {}
    for r in rows:
        k = phone_key(r.customer_phone)
        if not k:
            continue
        day = to_local(r.paid_at).date()
        c = by.setdefault(k, {"key": k, "orders": 0, "spent_cents": 0, "first": day})
        c["orders"] += 1
        c["spent_cents"] += r.total_cents
        c["last"], c["last_order_id"], c["last_order_no"] = day, r.id, r.order_no
        c["name"], c["phone"] = r.customer_name, r.customer_phone
        c["place"] = f"{r.neighborhood} · {r.city}".strip(" ·") if r.delivery == "entrega" else "Retirada na loja"
    top = max((c["spent_cents"] for c in by.values()), default=0) or 1
    promo = {phone_key(p) for p in session.scalars(sa.select(MarketingContact.phone).where(MarketingContact.merchant_id == merchant_id, MarketingContact.opted_in.is_(True)))}
    out = []
    for c in by.values():
        since = max(0, (today - c["last"]).days)
        score = round(RECENCY_POINTS * max(0.0, 1 - since / RECENCY_DAYS) + FREQ_POINTS * min(c["orders"], FREQ_CAP) / FREQ_CAP + VALUE_POINTS * c["spent_cents"] / top)
        out.append({**c, "days_since": since, "score": score, "segment": segment_of(score), "segment_name": SEGMENTS[segment_of(score)],
                    "avg_cents": round(c["spent_cents"] / c["orders"]), "loyal": c["orders"] >= 3, "promo": c["key"] in promo,
                    "first": c["first"].isoformat(), "last": c["last"].isoformat()})
    return out


def listing(session: Session, merchant_id: int, *, q: str = "", segment: str = "", sort: str = "quentes", limit: int = 50, offset: int = 0, today: date | None = None, paginate: bool = True) -> dict:
    items = _all(session, merchant_id, today)
    counts = {s: sum(1 for i in items if i["segment"] == s) for s in SEGMENTS}
    summary = {"customers": len(items), "repeat": sum(1 for i in items if i["orders"] >= 2), "revenue_cents": sum(i["spent_cents"] for i in items), **{f"{s}s": n for s, n in counts.items()}}
    if q:
        needle, digits = q.strip().lower(), "".join(ch for ch in q if ch.isdigit())
        items = [i for i in items if needle in i["name"].lower() or (digits and digits in i["phone"])]
    if segment in SEGMENTS:
        items = [i for i in items if i["segment"] == segment]
    keys = {"quentes": lambda i: (-i["score"], -i["spent_cents"], i["name"].lower()), "gasto": lambda i: (-i["spent_cents"], i["days_since"]),
            "pedidos": lambda i: (-i["orders"], -i["spent_cents"]), "recente": lambda i: (i["days_since"], -i["spent_cents"])}
    items.sort(key=keys.get(sort, keys["quentes"]))
    total = len(items)
    if paginate:
        items = items[offset: offset + max(1, min(limit, 200))]
    return {"items": items, "total": total, "counts": counts, "summary": summary}


def history(session: Session, merchant_id: int, key: str) -> list[dict]:
    rows = session.execute(
        sa.select(Order.id, Order.order_no, Order.status, Order.total_cents, Order.paid_at, Order.delivery, Checkout.customer_phone)
        .join(Checkout, Checkout.id == Order.checkout_id)
        .where(scope(session, merchant_id), Order.paid_at.is_not(None), Order.status.in_(COUNTED))
        .order_by(Order.paid_at.desc(), Order.id.desc())
    ).all()
    return [{"id": r.id, "order_no": r.order_no, "status_name": STATUS[r.status], "total_cents": r.total_cents, "paid_at": r.paid_at.isoformat(), "delivery": r.delivery}
            for r in rows if phone_key(r.customer_phone) == key]


def to_csv(session: Session, merchant_id: int, **f) -> str:
    items = listing(session, merchant_id, paginate=False, **f)["items"]
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow(["Cliente", "WhatsApp", "Situação", "Pontuação", "Pedidos", "Total gasto (R$)", "Ticket médio (R$)", "Primeira compra", "Última compra", "Dias sem comprar", "Local", "Aceita promoções"])
    money = lambda c: f"{c / 100:.2f}".replace(".", ",")
    br = lambda iso: "/".join(reversed(iso.split("-")))
    for i in items:
        w.writerow([i["name"], i["phone"], i["segment_name"], i["score"], i["orders"], money(i["spent_cents"]), money(i["avg_cents"]), br(i["first"]), br(i["last"]), i["days_since"], i["place"], "sim" if i["promo"] else "não"])
    return "﻿" + buf.getvalue()
