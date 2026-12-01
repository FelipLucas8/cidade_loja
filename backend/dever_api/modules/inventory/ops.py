"""Casos de uso do estoque para o painel: valida que o SKU é da loja e junta regra + estoque + livro-razão."""
from __future__ import annotations

import uuid

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core.errors import AppError, ConflictError, NotFoundError
from ..catalog.models import Product, Variant
from ..catalog.service import default_location, effective_cost, effective_price, variant_label
from ..merchants.models import Channel
from . import service as inv
from .models import AllocationDefault, AllocationOverride, StockMovement


def _variant(session: Session, merchant_id: int, variant_id: int) -> Variant:
    var = session.get(Variant, variant_id)
    if var is None or var.merchant_id != merchant_id:
        raise NotFoundError("Opção do produto não encontrada.")
    return var


def receive(session: Session, merchant_id: int, user_id: int, variant_id: int, qty: int, unit_cost_cents: int | None, note: str) -> dict:
    var = _variant(session, merchant_id, variant_id)
    p = session.get(Product, var.product_id)
    loc = default_location(session, merchant_id)
    cost = unit_cost_cents if unit_cost_cents is not None else effective_cost(p, var)
    shares = inv.receive(session, merchant_id, var.id, loc.id, qty, reason="purchase", unit_cost_cents=cost, actor_user_id=user_id, note=note)
    if unit_cost_cents is not None and unit_cost_cents != p.cost_cents:
        p.cost_cents = unit_cost_cents  # o custo mais recente vale para os próximos relatórios
    return {"shares": shares, "total": inv.on_hand_total(session, merchant_id, var.id)}


def adjust(session: Session, merchant_id: int, user_id: int, data: dict) -> dict:
    var = _variant(session, merchant_id, data["variant_id"])
    if data["delta"] == 0:
        raise AppError("O ajuste não pode ser zero.", 422)
    loc = default_location(session, merchant_id)
    inv.adjust(session, merchant_id, var.id, loc.id, data["channel"], data["delta"], reason=data["reason"], actor_user_id=user_id, note=data.get("note", ""))
    return {"total": inv.on_hand_total(session, merchant_id, var.id)}


def reallocate(session: Session, merchant_id: int, user_id: int, data: dict) -> dict:
    var = _variant(session, merchant_id, data["variant_id"])
    if data["from_channel"] == data["to_channel"]:
        raise AppError("Escolha dois canais diferentes.", 422)
    loc = default_location(session, merchant_id)
    inv.reallocate(session, merchant_id, var.id, loc.id, data["from_channel"], data["to_channel"], data["qty"], actor_user_id=user_id, note="remanejamento manual")
    return {"total": inv.on_hand_total(session, merchant_id, var.id)}


# ------------------------------------------------------------------ regras de divisão
def _rule_dict(r) -> dict:
    return {"mode": r.mode, "percent": r.percent_bp / 100, "fixed_qty": r.fixed_qty, "safety_qty": r.safety_qty}


def allocation(session: Session, merchant_id: int) -> dict:
    out = {"channels": []}
    for ch in session.scalars(sa.select(Channel).where(Channel.kind == "online", Channel.active.is_(True)).order_by(Channel.id)):
        d = session.get(AllocationDefault, (merchant_id, ch.id))
        overrides = session.execute(
            sa.select(AllocationOverride, Variant, Product).join(Variant, Variant.id == AllocationOverride.variant_id).join(Product, Product.id == Variant.product_id)
            .where(AllocationOverride.merchant_id == merchant_id, AllocationOverride.channel_id == ch.id)
        ).all()
        out["channels"].append({
            "channel": ch.code, "name": ch.name,
            "default": _rule_dict(d) if d else {"mode": "none", "percent": 0, "fixed_qty": 0, "safety_qty": 0},
            "overrides": [{"variant_id": var.id, "label": f"{p.name} · {variant_label(var)}", "sku": var.sku, **_rule_dict(o)} for o, var, p in overrides],
        })
    return out


def _channel(session: Session, code: str) -> Channel:
    ch = session.scalar(sa.select(Channel).where(Channel.code == code, Channel.kind == "online"))
    if ch is None:
        raise NotFoundError("Canal não encontrado.")
    return ch


def _apply(rule, data: dict) -> None:
    rule.mode, rule.percent_bp = data["mode"], int(round(data.get("percent", 0) * 100))
    rule.fixed_qty, rule.safety_qty = data.get("fixed_qty", 0), data.get("safety_qty", 0)
    if rule.mode == "percent" and rule.percent_bp <= 0:
        raise AppError("Informe a porcentagem que vai para o canal.", 422)


def rebalance_all(session: Session, merchant_id: int, user_id: int, channel_code: str, variant_ids: list[int] | None = None) -> int:
    loc = default_location(session, merchant_id)
    q = sa.select(Variant.id).where(Variant.merchant_id == merchant_id, Variant.active.is_(True))
    if variant_ids is not None:
        q = q.where(Variant.id.in_(variant_ids))
    moved = 0
    for vid in session.scalars(q).all():
        moved += abs(inv.rebalance_to_target(session, merchant_id, vid, loc.id, channel_code, actor_user_id=user_id))
    return moved


def set_default_rule(session: Session, merchant_id: int, user_id: int, channel_code: str, data: dict) -> dict:
    ch = _channel(session, channel_code)
    d = session.get(AllocationDefault, (merchant_id, ch.id))
    if d is None:
        d = AllocationDefault(merchant_id=merchant_id, channel_id=ch.id)
        session.add(d)
    _apply(d, data)
    session.flush()
    moved = rebalance_all(session, merchant_id, user_id, channel_code) if data.get("apply_to_existing") else 0
    return {"moved": moved, **allocation(session, merchant_id)}


def set_override(session: Session, merchant_id: int, user_id: int, channel_code: str, variant_id: int, data: dict) -> dict:
    ch = _channel(session, channel_code)
    var = _variant(session, merchant_id, variant_id)
    o = session.scalar(sa.select(AllocationOverride).where(AllocationOverride.variant_id == var.id, AllocationOverride.channel_id == ch.id))
    if o is None:
        o = AllocationOverride(merchant_id=merchant_id, variant_id=var.id, channel_id=ch.id)
        session.add(o)
    _apply(o, data)
    session.flush()
    moved = rebalance_all(session, merchant_id, user_id, channel_code, [var.id]) if data.get("apply_to_existing") else 0
    return {"moved": moved, **allocation(session, merchant_id)}


def clear_override(session: Session, merchant_id: int, channel_code: str, variant_id: int) -> dict:
    ch = _channel(session, channel_code)
    session.execute(sa.delete(AllocationOverride).where(AllocationOverride.merchant_id == merchant_id, AllocationOverride.variant_id == variant_id, AllocationOverride.channel_id == ch.id))
    return allocation(session, merchant_id)


# ------------------------------------------------------------------ livro-razão e conferência
def movements(session: Session, merchant_id: int, variant_id: int | None = None, limit: int = 100, product_id: int | None = None) -> list[dict]:
    q = (
        sa.select(StockMovement, Variant, Product, Channel)
        .join(Variant, Variant.id == StockMovement.variant_id).join(Product, Product.id == Variant.product_id).join(Channel, Channel.id == StockMovement.channel_id)
        .where(StockMovement.merchant_id == merchant_id).order_by(StockMovement.id.desc()).limit(min(limit, 500))
    )
    if variant_id:
        q = q.where(StockMovement.variant_id == variant_id)
    if product_id:
        q = q.where(Variant.product_id == product_id)
    return [
        {"id": m.id, "at": m.created_at.isoformat(), "delta": m.delta, "reason": m.reason, "channel": ch.code, "note": m.note, "variant_id": var.id, "sku": var.sku, "product": p.name, "label": variant_label(var),
         "unit_price_cents": m.unit_price_cents, "unit_cost_cents": m.unit_cost_cents}
        for m, var, p, ch in session.execute(q)
    ]


def reconcile(session: Session, merchant_id: int) -> dict:
    bad = inv.reconcile(session, merchant_id)
    return {"ok": not bad, "problems": bad}


# ------------------------------------------------------------------ balcão
def counter_sale(session: Session, merchant_id: int, user_id: int, lines: list[dict], note: str) -> dict:
    loc = default_location(session, merchant_id)
    sale_id = uuid.uuid4().hex[:12]
    out, total = [], 0
    for ln in lines:
        var = _variant(session, merchant_id, ln["variant_id"])
        p = session.get(Product, var.product_id)
        price = ln.get("unit_price_cents")
        price = effective_price(p, var) if price is None else price
        try:
            mv = inv.sell_counter(session, merchant_id, var.id, loc.id, ln["qty"], unit_price_cents=price, unit_cost_cents=effective_cost(p, var), actor_user_id=user_id, note=note or f"Balcão {sale_id}")
        except inv.InsufficientStock:
            raise ConflictError(f"{p.name} ({variant_label(var)}): não há peças suficientes no balcão.")
        total += price * ln["qty"]
        out.append({"movement_id": mv.id, "product": p.name, "label": variant_label(var), "qty": ln["qty"], "unit_price_cents": price})
    return {"sale_id": sale_id, "total_cents": total, "lines": out}


def refund_counter(session: Session, merchant_id: int, user_id: int, movement_id: int) -> dict:
    mv = session.get(StockMovement, movement_id)
    if mv is None or mv.merchant_id != merchant_id or mv.reason != "sale" or mv.ref_type != "counter":
        raise NotFoundError("Venda não encontrada.")
    if session.scalar(sa.select(StockMovement.id).where(StockMovement.merchant_id == merchant_id, StockMovement.ref_type == "refund", StockMovement.ref_id == str(mv.id))):
        raise ConflictError("Essa venda já foi devolvida.")
    inv.give_back(session, merchant_id, mv.variant_id, mv.location_id, "store", -mv.delta, ref_type="refund", ref_id=mv.id, actor_user_id=user_id, idempotency_key=f"refund:{mv.id}", unit_price_cents=mv.unit_price_cents, unit_cost_cents=mv.unit_cost_cents, note="Devolução de venda do balcão")
    return {"ok": True}


def sellable(session: Session, merchant_id: int) -> list[dict]:
    """Opções com peça livre (balcão + online), para a tela de venda no balcão escolher."""
    from ..catalog.models import ProductPhoto, ProductType
    from ..catalog.service import media_url

    rows = session.execute(
        sa.select(Variant, Product, ProductType).join(Product, Product.id == Variant.product_id).join(ProductType, ProductType.id == Product.type_id)
        .where(Variant.merchant_id == merchant_id, Variant.active.is_(True), Product.active.is_(True)).order_by(Product.name, Variant.position, Variant.id)
    ).all()
    lv = inv.levels(session, merchant_id, [r[0].id for r in rows])
    photos = {}
    for ph in list(session.scalars(sa.select(ProductPhoto).where(ProductPhoto.merchant_id == merchant_id).order_by(ProductPhoto.position, ProductPhoto.id)))[::-1]:
        photos[ph.product_id] = ph.main_path
    out = []
    for var, p, t in rows:
        free = sum(max(0, a - b) for a, b in (inv.level_of(lv, var.id, c) for c in ("store", "online")))
        if free <= 0:
            continue
        out.append({"variant_id": var.id, "product_id": p.id, "name": p.name, "code": p.code, "sku": var.sku, "label": variant_label(var), "option_name": t.label1, "photo": media_url(photos.get(p.id, "")), "available": free, "price_cents": effective_price(p, var)})
    return out
