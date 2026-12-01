"""Números do painel, lista de vendas, exportações em CSV e checklist de primeiros passos."""
from __future__ import annotations

import csv
import io
from collections import defaultdict
from datetime import datetime, timedelta

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core.db import utcnow
from ...core.timez import local_today, to_local
from ..catalog.models import Product, ProductPhoto, ProductType, Variant
from ..catalog.service import admin_product_dict, media_url, variant_label
from ..inventory import service as inv
from ..inventory.models import StockMovement
from ..merchants.models import Channel, Merchant, MerchantProfile
from ..orders.models import Order

CHANNEL_NAMES = {"store": "Loja física", "online": "Loja online"}


def sales_rows(session: Session, merchant_id: int, days: int) -> list[dict]:
    """Vendas (+) e devoluções (−) dos últimos `days` dias, com preço e custo da época. Vêm do livro-razão."""
    since = utcnow() - timedelta(days=days + 1)
    q = (
        sa.select(StockMovement, Variant, Product, Channel.code)
        .join(Variant, Variant.id == StockMovement.variant_id).join(Product, Product.id == Variant.product_id).join(Channel, Channel.id == StockMovement.channel_id)
        .where(StockMovement.merchant_id == merchant_id, StockMovement.created_at >= since, sa.or_(StockMovement.reason == "sale", sa.and_(StockMovement.reason == "return", StockMovement.unit_price_cents.is_not(None))))
        .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
    )
    out = []
    for m, var, p, ch in session.execute(q):
        price = m.unit_price_cents if m.unit_price_cents is not None else p.price_cents
        cost = m.unit_cost_cents if m.unit_cost_cents is not None else p.cost_cents
        qty = -m.delta  # venda: +, devolução: −
        out.append({"id": m.id, "at": m.created_at, "day": to_local(m.created_at).date(), "qty": qty, "reason": m.reason, "channel": ch, "product_id": p.id, "product": p.name, "code": p.code,
                    "label": variant_label(var), "sku": var.sku, "price": price, "cost": cost, "revenue": qty * price, "profit": qty * (price - cost), "ref_type": m.ref_type, "ref_id": m.ref_id, "note": m.note})
    return out


def dashboard(session: Session, merchant_id: int, days: int = 30) -> dict:
    days = max(7, min(days, 365))
    prof = session.get(MerchantProfile, merchant_id)
    today = local_today()
    start = today - timedelta(days=days - 1)
    prev_start = start - timedelta(days=days)
    prods = list(session.scalars(sa.select(Product).where(Product.merchant_id == merchant_id, Product.active.is_(True))))
    ids = [p.id for p in prods]
    vs: dict[int, list[Variant]] = defaultdict(list)
    for var in session.scalars(sa.select(Variant).where(Variant.product_id.in_(ids), Variant.active.is_(True))) if ids else []:
        vs[var.product_id].append(var)
    lv = inv.levels(session, merchant_id, [x.id for g in vs.values() for x in g])
    pieces = cost = value = 0
    per_product: dict[int, int] = {}
    for p in prods:
        n = sum(sum(inv.level_of(lv, x.id, c)[0] for c in ("store", "online")) for x in vs[p.id])
        per_product[p.id] = n
        pieces += n
        cost += n * p.cost_cents
        value += n * p.price_cents
    out_of_stock = sum(1 for n in per_product.values() if n == 0)

    alerts = []
    for p in prods:
        thr = p.low_stock_threshold if p.low_stock_threshold is not None else prof.low_stock_default
        for x in vs[p.id]:
            q = sum(inv.level_of(lv, x.id, c)[0] for c in ("store", "online"))
            if q <= thr:
                alerts.append({"product_id": p.id, "variant_id": x.id, "name": p.name, "code": p.code, "label": variant_label(x), "qty": q, "min_qty": thr})
    alerts.sort(key=lambda a: (a["qty"], a["name"]))

    cats: dict[str, dict] = defaultdict(lambda: {"value": 0, "pieces": 0})
    for p in prods:
        c = cats[p.category or "Sem categoria"]
        c["value"] += per_product[p.id] * p.price_cents
        c["pieces"] += per_product[p.id]
    by_category = sorted(({"name": k, **v} for k, v in cats.items() if v["pieces"] > 0), key=lambda x: -x["value"])[:8]

    rows = sales_rows(session, merchant_id, days * 2)
    cur = [r for r in rows if start <= r["day"] <= today]
    prev = [r for r in rows if prev_start <= r["day"] < start]
    revenue, profit, units = sum(r["revenue"] for r in cur), sum(r["profit"] for r in cur), sum(r["qty"] for r in cur)
    prev_revenue = sum(r["revenue"] for r in prev)
    per_day: dict = defaultdict(int)
    for r in cur:
        per_day[r["day"]] += r["revenue"]
    series = [{"label": (start + timedelta(days=i)).strftime("%d/%m"), "value": per_day[start + timedelta(days=i)]} for i in range(days)]
    photos = {ph.product_id: ph.main_path for ph in list(session.scalars(sa.select(ProductPhoto).where(ProductPhoto.product_id.in_(ids)).order_by(ProductPhoto.position, ProductPhoto.id)))[::-1]} if ids else {}
    agg: dict[int, dict] = defaultdict(lambda: {"qty": 0, "revenue": 0, "profit": 0})
    for r in cur:
        a = agg[r["product_id"]]
        a["name"], a["qty"], a["revenue"], a["profit"] = r["product"], a["qty"] + r["qty"], a["revenue"] + r["revenue"], a["profit"] + r["profit"]
    top = sorted(({**a, "product_id": pid, "photo": media_url(photos.get(pid, ""))} for pid, a in agg.items() if a["qty"] > 0), key=lambda x: (-x["qty"], -x["revenue"]))[:5]
    sold = {pid for pid, a in agg.items() if a["qty"] > 0}
    cutoff = utcnow() - timedelta(days=14)
    dead = sorted(
        ({"product_id": p.id, "name": p.name, "photo": media_url(photos.get(p.id, "")), "pieces": per_product[p.id], "tied_cents": per_product[p.id] * (p.cost_cents or p.price_cents)}
         for p in prods if per_product[p.id] > 0 and p.id not in sold and p.created_at < cutoff),
        key=lambda x: -x["tied_cents"],
    )[:5]
    chan: dict[str, int] = defaultdict(int)
    for r in cur:
        chan[CHANNEL_NAMES.get(r["channel"], r["channel"])] += r["revenue"]
    channels = sorted(({"name": n, "value": v} for n, v in chan.items() if v > 0), key=lambda x: -x["value"])
    waiting = session.scalar(sa.select(sa.func.count(Order.id)).where(Order.merchant_id == merchant_id, Order.status == "aguardando_pagamento")) or 0
    to_ship = session.scalar(sa.select(sa.func.count(Order.id)).where(Order.merchant_id == merchant_id, Order.status.in_(("pago", "separando")))) or 0
    return {
        "days": days, "kpi": {"products": len(prods), "pieces": pieces, "cost_cents": cost, "value_cents": value}, "potential_cents": value - cost, "out_of_stock": out_of_stock,
        "alerts": alerts[:12], "by_category": by_category, "revenue_cents": revenue, "profit_cents": profit, "units": units, "tickets": len([r for r in cur if r["qty"] > 0]),
        "growth_pct": None if prev_revenue <= 0 or len([r for r in prev if r["qty"] > 0]) < 5 else round((revenue - prev_revenue) / prev_revenue * 100),
        "margin_pct": None if revenue <= 0 else round(profit / revenue * 100), "series": series, "top": top, "dead": dead, "channels": channels,
        "orders": {"waiting_payment": int(waiting), "to_ship": int(to_ship)},
    }


def sales_list(session: Session, merchant_id: int, days: int = 30) -> dict:
    from ..orders.models import OrderItem

    rows = sales_rows(session, merchant_id, days)
    refunded = set(session.scalars(sa.select(StockMovement.ref_id).where(StockMovement.merchant_id == merchant_id, StockMovement.ref_type == "refund")))
    res_ids = [int(r["ref_id"]) for r in rows if r["ref_type"] == "reservation" and r["ref_id"].isdigit()]
    item_ids = [int(r["ref_id"]) for r in rows if r["ref_type"] == "order_item" and r["ref_id"].isdigit()]
    by_res = dict(session.execute(sa.select(OrderItem.reservation_id, OrderItem.order_id).where(OrderItem.reservation_id.in_(res_ids))).all()) if res_ids else {}
    by_item = dict(session.execute(sa.select(OrderItem.id, OrderItem.order_id).where(OrderItem.id.in_(item_ids))).all()) if item_ids else {}
    out = []
    for r in rows[:500]:
        oid = by_res.get(int(r["ref_id"])) if r["ref_type"] == "reservation" and r["ref_id"].isdigit() else by_item.get(int(r["ref_id"])) if r["ref_type"] == "order_item" and r["ref_id"].isdigit() else None
        out.append({**r, "at": r["at"].isoformat(), "day": r["day"].isoformat(), "order_id": oid, "refunded": str(r["id"]) in refunded, "can_refund": r["ref_type"] == "counter" and r["qty"] > 0 and str(r["id"]) not in refunded})
    return {"items": out, "revenue_cents": sum(r["revenue"] for r in rows), "profit_cents": sum(r["profit"] for r in rows)}


def checklist(session: Session, merchant_id: int) -> dict:
    prof = session.get(MerchantProfile, merchant_id)
    m = session.get(Merchant, merchant_id)
    prods = list(session.scalars(sa.select(Product).where(Product.merchant_id == merchant_id)))
    photo_ids = set(session.scalars(sa.select(ProductPhoto.product_id).where(ProductPhoto.merchant_id == merchant_id)))
    real = len(prods)
    with_photo = len([p for p in prods if p.id in photo_ids])
    costs = len([p for p in prods if p.cost_cents > 0])
    sales = session.scalar(sa.select(sa.func.count(StockMovement.id)).where(StockMovement.merchant_id == merchant_id, StockMovement.reason == "sale")) or 0
    seller_ok = bool(m.legal_name and m.doc and prof.address and prof.email)
    items = [
        {"title": "Dar nome à loja e cadastrar o WhatsApp", "done": prof.store_name not in ("", "Minha loja") and bool(prof.whatsapp), "link": "/admin/config", "hint": "Em Configurações, preencha o nome, o WhatsApp e o Instagram."},
        {"title": "Cadastrar seus 5 primeiros produtos", "done": real >= 5, "link": "/admin/produtos/novo", "hint": "Use as peças que você vai vender de verdade. Foto de celular com boa luz já serve."},
        {"title": "Colocar foto em todos eles", "done": real > 0 and with_photo == real, "link": "/admin/produtos", "hint": "Sem foto o produto quase não vende no Instagram."},
        {"title": "Informar o custo de cada produto", "done": real > 0 and costs == real, "link": "/admin/produtos", "hint": "Sem o custo o painel não calcula o lucro."},
        {"title": "Registrar a primeira venda", "done": sales >= 1, "link": "/admin/vendas", "hint": "Registre cada venda na hora, mesmo as feitas pelo WhatsApp."},
        {"title": "Configurar o Pix para receber pelo site", "done": bool(prof.pix_key), "link": "/admin/config", "hint": "Sem a chave Pix o cliente faz o pedido, mas não vê o QR Code: você precisa mandar o Pix na mão."},
        {"title": "Preencher quem vende (nome, CPF ou CNPJ, endereço e e-mail)", "done": seller_ok, "link": "/admin/config", "hint": "A lei do e-commerce (Decreto 7.962/2013) exige mostrar quem vende e como falar com a loja. Aparece no rodapé e nas políticas."},
        {"title": "Colocar a loja na internet e pôr o link no Instagram", "done": bool(prof.public_url), "link": "/admin/config", "hint": "Depois de publicar, informe o endereço da loja em Configurações."},
    ]
    done = sum(1 for i in items if i["done"])
    return {"steps": items, "done": done, "total": len(items), "next": next((i for i in items if not i["done"]), None)}


# ------------------------------------------------------------------ CSV (abre direto no Excel brasileiro: ; e UTF-8 com BOM)
def _csv(header: list[str], rows: list[list]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
    return "﻿" + buf.getvalue()


def _money(c) -> str:
    return f"{(c or 0) / 100:.2f}".replace(".", ",")


def export_stock(session: Session, merchant_id: int) -> str:
    prof = session.get(MerchantProfile, merchant_id)
    prods = list(session.scalars(sa.select(Product).where(Product.merchant_id == merchant_id).order_by(Product.code)))
    types = {t.id: t.name for t in session.scalars(sa.select(ProductType))}
    vs: dict[int, list[Variant]] = defaultdict(list)
    for var in session.scalars(sa.select(Variant).where(Variant.merchant_id == merchant_id).order_by(Variant.position, Variant.id)):
        vs[var.product_id].append(var)
    lv = inv.levels(session, merchant_id)
    rows = []
    for p in prods:
        for x in vs[p.id]:
            so, sr = inv.level_of(lv, x.id, "store")
            oo, orr = inv.level_of(lv, x.id, "online")
            rows.append([p.code, x.sku, p.name, types.get(p.type_id, ""), p.category, p.brand, p.supplier, x.option1, x.option2, x.barcode, _money(p.price_cents), _money(p.cost_cents), so, oo, orr, so + oo, "sim" if p.active and x.active else "não"])
    return _csv(["Código", "SKU", "Produto", "Tipo", "Categoria", "Marca", "Fornecedor", "Opção 1", "Opção 2", "Código de barras", "Preço (R$)", "Custo (R$)", "No balcão", "No online", "Reservadas online", "Total", "Ativo"], rows)


def export_sales(session: Session, merchant_id: int, days: int = 90) -> str:
    rows = [[to_local(r["at"]).strftime("%d/%m/%Y %H:%M"), "Venda" if r["qty"] > 0 else "Devolução", CHANNEL_NAMES.get(r["channel"], r["channel"]), r["code"], r["product"], r["label"], r["qty"], _money(r["price"]), _money(r["cost"]), _money(r["revenue"]), _money(r["profit"])] for r in sales_rows(session, merchant_id, days)]
    return _csv(["Data", "Tipo", "Canal", "Código", "Produto", "Opção", "Quantidade", "Preço (R$)", "Custo (R$)", "Receita (R$)", "Lucro (R$)"], rows)
