"""Lojas parceiras: contrato (plano, comissão, parte do estoque no e-commerce), extrato, repasse e acesso.

A Cidade Loja (a loja da plataforma) vende para o cliente e fica com o dinheiro do Pix. Cada pedido de uma loja parceira guarda
quanto é comissão e quanto é da loja. O repasse só é liberado depois da entrega e do prazo de arrependimento (7 dias).
"""
from __future__ import annotations

import secrets
from datetime import timedelta

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core import validators as v
from ...core.db import utcnow
from ...core.errors import AppError, ConflictError, NotFoundError
from ...core.security import hash_password
from ..catalog.models import Product, Variant
from ..inventory import ops
from ..inventory.models import StockBucket
from ..merchants import service as merchants
from ..merchants.models import Channel, Membership, Merchant, MerchantChannel, MerchantProfile, User
from ..orders.models import Checkout, Order, OrderItem
from ..orders.service import CLOSED, REGRET_DAYS, STATUS, media_url
from ..payments.models import Payment, Payout, PaymentSplit

PLANS = {"subscription": "Mensalidade", "commission": "Comissão por venda", "own": "Loja da Cidade Loja"}
BILLING = {"trial": "Período de teste", "ok": "Em dia", "overdue": "Em atraso"}


def _partner(session: Session, merchant_id: int) -> Merchant:
    m = session.get(Merchant, merchant_id)
    if m is None or m.is_platform_owner:
        raise NotFoundError("Loja parceira não encontrada.")
    return m


def _online_channel(session: Session) -> Channel:
    return session.scalar(sa.select(Channel).where(Channel.code == "online"))


def temp_password() -> str:
    return secrets.token_urlsafe(9)  # 12 caracteres; mostrado uma vez para a Cidade Loja repassar ao dono da loja


def _apply_contract(session: Session, m: Merchant, user_id: int, *, plan: str, fee_cents: int, online_percent: float, commission_percent: float) -> None:
    ch = _online_channel(session)
    mc = session.get(MerchantChannel, (m.id, ch.id))
    if plan == "commission":
        if online_percent <= 0:
            raise AppError("No plano com comissão, informe que porcentagem do estoque vai para o e-commerce.", 422)
        if commission_percent <= 0:
            raise AppError("No plano com comissão, informe a comissão por venda (em %).", 422)
        mc.commission_bps = int(round(commission_percent * 100))
        ops.set_default_rule(session, m.id, user_id, "online", {"mode": "percent", "percent": online_percent})
    else:
        mc.commission_bps = 0
        ops.set_default_rule(session, m.id, user_id, "online", {"mode": "none"})
    m.plan, m.monthly_fee_cents = plan, fee_cents


def create(session: Session, user_id: int, data: dict) -> dict:
    email = data["email"].strip().lower()
    if not v.valid_email(email):
        raise AppError("E-mail inválido. Exemplo: dono@lojaparceira.com.br", 422)
    name = v.clean_person(data["owner_name"])
    store = v.clean_text(data["store_name"], 80)
    if len(name) < 2 or len(store) < 2:
        raise AppError("Informe o nome da loja e o nome do dono.", 422)
    m = merchants.create_merchant(session, store_name=store, platform_owner=False, online_share="none")
    password = None
    user = session.scalar(sa.select(User).where(User.email == email))
    if user is None:
        password = temp_password()
        user = User(email=email, name=name, password_hash=hash_password(password))
        session.add(user)
        session.flush()
    session.add(Membership(user_id=user.id, merchant_id=m.id, role="owner"))
    session.flush()
    _apply_contract(session, m, user_id, plan=data["plan"], fee_cents=data.get("monthly_fee_cents", 0), online_percent=data.get("online_percent", 0), commission_percent=data.get("commission_percent", 0))
    m.billing_status = "trial"
    session.flush()
    return {"partner": detail(session, m.id), "login": {"email": email, "password": password, "existing_user": password is None}}


def update(session: Session, user_id: int, merchant_id: int, data: dict) -> dict:
    m = _partner(session, merchant_id)
    ch = _online_channel(session)
    mc = session.get(MerchantChannel, (m.id, ch.id))
    current = overview_row(session, m)
    plan = data.get("plan") or m.plan
    if "plan" in data and data["plan"] or "online_percent" in data or "commission_percent" in data:
        _apply_contract(
            session, m, user_id, plan=plan,
            fee_cents=data["monthly_fee_cents"] if data.get("monthly_fee_cents") is not None else m.monthly_fee_cents,
            online_percent=data["online_percent"] if data.get("online_percent") is not None else current["online_percent"],
            commission_percent=data["commission_percent"] if data.get("commission_percent") is not None else current["commission_percent"],
        )
    elif data.get("monthly_fee_cents") is not None:
        m.monthly_fee_cents = data["monthly_fee_cents"]
    for k in ("billing_status", "status", "share_buyer_for_invoice"):
        if data.get(k) is not None:
            setattr(m, k, data[k])
    session.flush()
    return detail(session, m.id)


def new_password(session: Session, merchant_id: int) -> dict:
    m = _partner(session, merchant_id)
    owner = session.scalar(sa.select(User).join(Membership, Membership.user_id == User.id).where(Membership.merchant_id == m.id, Membership.role == "owner").order_by(User.id))
    if owner is None:
        raise NotFoundError("Essa loja não tem um dono cadastrado.")
    others = session.scalar(sa.select(sa.func.count(Membership.merchant_id)).where(Membership.user_id == owner.id, Membership.merchant_id != m.id)) or 0
    if others or owner.is_platform_admin:
        raise ConflictError("Esse dono também entra em outra loja. A senha dele não pode ser trocada por aqui.")
    password = temp_password()
    owner.password_hash = hash_password(password)
    return {"email": owner.email, "password": password}


# ------------------------------------------------------------------ visão geral e extrato
def _money_parts(session: Session, merchant_id: int) -> dict:
    now = utcnow()
    limit = timedelta(days=REGRET_DAYS)
    rows = session.execute(
        sa.select(Order, PaymentSplit).outerjoin(PaymentSplit, PaymentSplit.order_id == Order.id).where(Order.merchant_id == merchant_id, Order.paid_at.is_not(None))
    ).all()
    t = {"gross_cents": 0, "fee_cents": 0, "net_cents": 0, "released_cents": 0, "paid_out_cents": 0, "in_progress_cents": 0}
    for o, sp in rows:
        if o.status in CLOSED:
            continue
        t["gross_cents"] += o.total_cents
        t["fee_cents"] += o.platform_fee_cents
        t["net_cents"] += o.merchant_net_cents
        if sp is not None and sp.status == "paid_out":
            t["paid_out_cents"] += o.merchant_net_cents
        elif o.status == "entregue" and o.delivered_at and now >= o.delivered_at + limit:
            t["released_cents"] += o.merchant_net_cents
        else:
            t["in_progress_cents"] += o.merchant_net_cents
    return t


def overview_row(session: Session, m: Merchant) -> dict:
    ch = _online_channel(session)
    mc = session.get(MerchantChannel, (m.id, ch.id))
    from ..inventory.models import AllocationDefault

    rule = session.get(AllocationDefault, (m.id, ch.id))
    prof = session.get(MerchantProfile, m.id)
    owner = session.scalar(sa.select(User).join(Membership, Membership.user_id == User.id).where(Membership.merchant_id == m.id, Membership.role == "owner").order_by(User.id))
    products = session.scalar(sa.select(sa.func.count(Product.id)).where(Product.merchant_id == m.id, Product.active.is_(True))) or 0
    online_pieces = session.scalar(
        sa.select(sa.func.coalesce(sa.func.sum(StockBucket.on_hand - StockBucket.reserved), 0)).where(StockBucket.merchant_id == m.id, StockBucket.channel_id == ch.id)
    ) or 0
    return {
        "id": m.id, "name": prof.store_name, "status": m.status, "plan": m.plan, "plan_name": PLANS[m.plan], "monthly_fee_cents": m.monthly_fee_cents,
        "billing_status": m.billing_status, "billing_name": BILLING[m.billing_status], "share_buyer_for_invoice": m.share_buyer_for_invoice,
        "commission_percent": (mc.commission_bps / 100) if mc else 0, "online_mode": rule.mode if rule else "none", "online_percent": (rule.percent_bp / 100) if rule and rule.mode == "percent" else 0,
        "owner_email": owner.email if owner else "", "owner_name": owner.name if owner else "", "whatsapp": prof.whatsapp, "address": prof.address, "doc": v.fmt_doc(m.doc) if m.doc else "",
        "products": int(products), "online_pieces": int(online_pieces), **_money_parts(session, m.id),
    }


def overview(session: Session) -> dict:
    ms = list(session.scalars(sa.select(Merchant).where(Merchant.is_platform_owner.is_(False)).order_by(Merchant.id)))
    items = [overview_row(session, m) for m in ms]
    return {"items": items, "totals": {k: sum(i[k] for i in items) for k in ("gross_cents", "fee_cents", "net_cents", "released_cents", "paid_out_cents", "in_progress_cents")}}


def detail(session: Session, merchant_id: int) -> dict:
    return overview_row(session, _partner(session, merchant_id))


def statement(session: Session, merchant_id: int) -> dict:
    """Extrato da loja parceira: o que foi vendido pelo e-commerce, a comissão e o que ela recebe. Sem telefone nem dados de quem comprou."""
    m = session.get(Merchant, merchant_id)
    now = utcnow()
    limit = timedelta(days=REGRET_DAYS)
    rows = session.execute(
        sa.select(Order, PaymentSplit, Checkout).join(Checkout, Checkout.id == Order.checkout_id).outerjoin(PaymentSplit, PaymentSplit.order_id == Order.id)
        .where(Order.merchant_id == merchant_id, Order.paid_at.is_not(None)).order_by(Order.paid_at.desc(), Order.id.desc())
    ).all()
    lines = []
    for o, sp, ck in rows:
        items = list(session.scalars(sa.select(OrderItem).where(OrderItem.order_id == o.id).order_by(OrderItem.id)))
        if o.status in CLOSED:
            state, state_name = "cancelado", STATUS[o.status]
        elif sp is not None and sp.status == "paid_out":
            state, state_name = "repassado", "Repassado"
        elif o.status == "entregue" and o.delivered_at and now >= o.delivered_at + limit:
            state, state_name = "liberado", "Liberado para repasse"
        elif o.status == "entregue":
            state, state_name = "andamento", f"Entregue; libera em {REGRET_DAYS} dias"
        else:
            state, state_name = "andamento", STATUS[o.status]
        line = {
            "order_id": o.id, "order_no": o.order_no, "paid_at": o.paid_at.isoformat(), "status": o.status, "status_name": STATUS[o.status], "state": state, "state_name": state_name,
            "items": [{"name": i.product_name, "label": i.option_label, "option_name": i.option_name, "qty": i.qty, "unit_price_cents": i.unit_price_cents, "sku": i.sku, "photo": media_url(i.photo)} for i in items],
            "pieces": sum(i.qty for i in items), "gross_cents": o.total_cents, "commission_bps": o.commission_bps, "fee_cents": o.platform_fee_cents, "net_cents": o.merchant_net_cents,
            "invoice": {"number": o.invoice_number, "key": o.invoice_key} if o.invoice_number else None,
            "invoice_pending": not o.invoice_number and o.status not in CLOSED, "delivery": o.delivery, "picked_up": o.picked_up_at is not None,
        }
        if m.share_buyer_for_invoice and o.status not in CLOSED:
            # só o necessário para a loja emitir a nota fiscal ao comprador; nunca o telefone
            line["buyer"] = {"name": ck.customer_name, "address": f"{ck.street}, {ck.number}" + (f" ({ck.complement})" if ck.complement else "") if o.delivery == "entrega" else "Retirada",
                             "neighborhood": ck.neighborhood, "city": ck.city, "uf": ck.uf, "cep": ck.cep}
        lines.append(line)
    payouts = [{"id": p.id, "amount_cents": p.amount_cents, "reference": p.reference, "paid_at": p.paid_at.isoformat() if p.paid_at else None}
               for p in session.scalars(sa.select(Payout).where(Payout.merchant_id == merchant_id).order_by(Payout.id.desc()).limit(24))]
    prof = session.get(MerchantProfile, merchant_id)
    return {"store": prof.store_name, "plan": m.plan, "plan_name": PLANS.get(m.plan, ""), "monthly_fee_cents": m.monthly_fee_cents, "billing_status": m.billing_status, "billing_name": BILLING.get(m.billing_status, ""),
            "regret_days": REGRET_DAYS, "totals": _money_parts(session, merchant_id), "lines": lines, "payouts": payouts, "pix_key": prof.pix_key, "share_buyer_for_invoice": m.share_buyer_for_invoice}


def payout(session: Session, merchant_id: int, reference: str) -> dict:
    """Marca como repassado tudo o que está liberado (entregue há mais de 7 dias). A transferência do Pix é feita por fora do sistema."""
    _partner(session, merchant_id)
    now = utcnow()
    limit = timedelta(days=REGRET_DAYS)
    rows = session.execute(
        sa.select(Order, PaymentSplit).join(PaymentSplit, PaymentSplit.order_id == Order.id)
        .where(Order.merchant_id == merchant_id, PaymentSplit.status == "pending", Order.status == "entregue", Order.delivered_at.is_not(None))
    ).all()
    due = [(o, sp) for o, sp in rows if now >= o.delivered_at + limit and sp.net_cents > 0]
    if not due:
        raise ConflictError(f"Não há valores liberados. O repasse só libera {REGRET_DAYS} dias depois da entrega.")
    p = Payout(merchant_id=merchant_id, amount_cents=sum(sp.net_cents for _, sp in due), status="paid", reference=v.clean_text(reference, 80), paid_at=now)
    session.add(p)
    session.flush()
    for _, sp in due:
        sp.status, sp.payout_id = "paid_out", p.id
    session.flush()
    return {"payout": {"id": p.id, "amount_cents": p.amount_cents, "orders": len(due)}, **statement(session, merchant_id)}
