"""Traz os dados do sistema antigo (SQLite, pasta data/) para o banco novo.

O que vem: configurações da loja, tipos, produtos, opções (SKU), fotos, estoque, histórico de vendas e devoluções
(com o preço e o custo da época), pedidos com itens, linha do tempo, entrega e pedido de devolução.
Os links de acompanhamento dos pedidos antigos continuam funcionando (o código do link é o mesmo).

Regras do estoque importado:
- O saldo atual de cada opção (mais as peças reservadas de pedidos ainda não pagos) vira uma entrada "saldo importado".
- As vendas antigas entram como vendas no livro-razão, na data em que aconteceram, e o saldo inicial é calculado para
  fechar a conta. Assim os relatórios continuam mostrando o histórico e a conferência de estoque fecha em zero.
- Pedidos ainda não pagos continuam com as peças reservadas.
- Produtos de exemplo do sistema antigo não são importados (use --com-exemplos para trazê-los).
"""
from __future__ import annotations

import shutil
import sqlite3
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.orm import Session

from .core import codes
from .core.errors import AppError
from .lib import pix
from .modules.catalog.models import Product, ProductPhoto, ProductType, Variant
from .modules.catalog.service import default_location
from .modules.inventory import service as inv
from .modules.inventory.models import StockBucket, StockMovement, StockReservation
from .modules.merchants import service as merchants
from .modules.merchants.models import Channel, Merchant, MerchantProfile
from .modules.orders.models import Checkout, Fulfillment, Order, OrderEvent, OrderItem, ReturnRequest
from .modules.payments.models import Payment, PaymentSplit

OPEN_STATUS = "aguardando_pagamento"
REMOVED = "Produto removido (histórico)"


def _dt(text: str | None) -> datetime | None:
    if not text:
        return None
    d = datetime.fromisoformat(text)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _rows(c: sqlite3.Connection, sql: str, *a) -> list[sqlite3.Row]:
    return c.execute(sql, a).fetchall()


def _has(c: sqlite3.Connection, table: str, col: str) -> bool:
    return any(r["name"] == col for r in c.execute(f"PRAGMA table_info({table})"))


def import_legacy(session: Session, data_dir: Path, media_dir: Path, *, with_demo: bool = False, merchant_id: int | None = None) -> dict:
    db_path = Path(data_dir) / "estoque.db"
    if not db_path.exists():
        raise AppError(f"Não achei {db_path}. Aponte para a pasta 'data' do sistema antigo.", 422)
    c = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    legacy_media = Path(data_dir) / "media"

    m = session.get(Merchant, merchant_id) if merchant_id else merchants.default_merchant(session)
    mid = m.id
    if session.scalar(sa.select(sa.func.count(Product.id)).where(Product.merchant_id == mid)):
        raise AppError("A loja nova já tem produtos. A importação só roda numa loja vazia, para não duplicar nada.", 409)
    loc = default_location(session, mid)
    report = defaultdict(int)

    # ------------------------------------------------------------ configurações
    st = {r["key"]: r["value"] for r in _rows(c, "SELECT key, value FROM settings")}
    p = session.get(MerchantProfile, mid)
    p.store_name = (st.get("store_name") or "Minha loja")[:80]
    p.city, p.instagram, p.public_url = st.get("city", "")[:60], st.get("instagram", "")[:30], st.get("public_url", "")[:200]
    wa = "".join(ch for ch in st.get("whatsapp", "") if ch.isdigit())
    p.whatsapp = ("55" + wa if len(wa) in (10, 11) else wa)[:15]
    p.accent = st.get("accent") if len(st.get("accent", "")) == 7 else "#111111"
    p.banner_title, p.banner_text, p.policy = st.get("banner_title", "")[:60], st.get("banner_text", "")[:160], st.get("policy", "")[:600]
    p.hours, p.delivery_eta, p.about = st.get("hours", "")[:80], st.get("delivery_eta", "")[:140], st.get("about", "")[:1200]
    p.pix_key, p.pix_key_type, p.pix_name = st.get("pix_key", "")[:77], st.get("pix_key_type", "")[:10], st.get("pix_name", "")[:25]
    p.delivery_fee_cents = int(st.get("delivery_fee") or 0)
    p.pickup_enabled, p.pickup_address = st.get("pickup_enabled") == "1", st.get("pickup_address", "")[:200]
    p.delivery_city_only = st.get("delivery_city_only") == "1"
    p.reserve_hours = int(st.get("reserve_hours") or 24)
    p.low_stock_default = int(st.get("low_stock") or 2)
    p.address, p.email = st.get("seller_address", "")[:200], st.get("seller_email", "")[:80]
    if st.get("seller_name"):
        m.legal_name = st["seller_name"][:120]
    doc = "".join(ch for ch in st.get("seller_doc", "") if ch.isdigit())
    if doc:
        m.doc, m.doc_type = doc, ("CNPJ" if len(doc) == 14 else "CPF")
    m.trade_name = p.store_name
    report["settings"] = 1

    # ------------------------------------------------------------ tipos
    types: dict[int, ProductType] = {}
    mine = {t.name.lower(): t for t in session.scalars(sa.select(ProductType).where(ProductType.merchant_id == mid))}
    for r in _rows(c, "SELECT * FROM product_types ORDER BY id"):
        t = mine.get(r["name"].lower())
        if t is None:
            code = r["code"] if r["code"] and r["code"] not in {x.code for x in mine.values()} else codes.unique_type_code(session, mid, r["name"])
            t = ProductType(merchant_id=mid, name=r["name"][:60], code=code[:3], label1=r["label1"][:30], label2=r["label2"][:30])
            session.add(t)
            session.flush()
            mine[r["name"].lower()] = t
            report["types"] += 1
        types[r["id"]] = t

    # ------------------------------------------------------------ produtos, opções e fotos
    has_demo = _has(c, "products", "is_demo")
    prods: dict[int, Product] = {}
    variants: dict[int, Variant] = {}
    used_codes = set()
    skip_products = set()
    for r in _rows(c, "SELECT * FROM products ORDER BY id"):
        if has_demo and r["is_demo"] and not with_demo:
            skip_products.add(r["id"])
            report["demo_skipped"] += 1
            continue
        t = types.get(r["type_id"]) or next(iter(types.values()))
        code = (r["code"] or "").strip()
        if not code or code in used_codes:
            code = codes.next_product_code(session, mid, t.code)
        used_codes.add(code)
        min_qty = r["min_qty"] if "min_qty" in r.keys() and r["min_qty"] is not None and r["min_qty"] >= 0 else None
        prod = Product(
            merchant_id=mid, type_id=t.id, code=code, name=r["name"][:120], description=r["description"] or "", category=(r["category"] or "")[:80], brand=(r["brand"] or "")[:80] if "brand" in r.keys() else "",
            supplier=(r["supplier"] or "")[:80] if "supplier" in r.keys() else "", low_stock_threshold=min_qty, price_cents=r["price_cents"], cost_cents=r["cost_cents"] if "cost_cents" in r.keys() else 0,
            active=bool(r["active"]), published_online=True, created_at=_dt(r["created_at"]),
        )
        session.add(prod)
        session.flush()
        prods[r["id"]] = prod
        report["products"] += 1
        photos = _rows(c, "SELECT * FROM photos WHERE product_id = ? ORDER BY position, id", r["id"])
        if not photos and r["photo_main"]:
            photos = [{"original": r["photo_original"], "main": r["photo_main"]}]
        for pos, ph in enumerate(photos):
            for name in (ph["original"], ph["main"]):
                src = legacy_media / name
                if src.exists():
                    media_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, media_dir / name)
            session.add(ProductPhoto(product_id=prod.id, merchant_id=mid, position=pos, original_path=ph["original"], main_path=ph["main"], alt=prod.name[:160]))
            report["photos"] += 1
    for r in _rows(c, "SELECT * FROM variants ORDER BY id"):
        prod = prods.get(r["product_id"])
        if prod is None:
            continue
        sku = (r["sku"] if "sku" in r.keys() else "") or codes.make_sku(prod.code, r["size"], r["color"])
        var = Variant(product_id=prod.id, merchant_id=mid, sku=codes.unique_sku(session, mid, sku), option1=r["size"][:40], option2=(r["color"] or "")[:40], position=r["id"])
        session.add(var)
        session.flush()
        variants[r["id"]] = var
        report["variants"] += 1

    # ------------------------------------------------------------ estoque: saldo inicial fechando com o histórico
    online = session.scalar(sa.select(Channel).where(Channel.code == "online"))
    store_ch = session.scalar(sa.select(Channel).where(Channel.code == "store"))
    reserved_open: dict[int, int] = defaultdict(int)
    for r in _rows(c, "SELECT oi.variant_id, SUM(oi.qty) AS q FROM order_items oi JOIN orders o ON o.id = oi.order_id WHERE o.status = ? GROUP BY oi.variant_id", OPEN_STATUS):
        reserved_open[r["variant_id"]] = r["q"]
    hist: dict[int, list] = defaultdict(list)
    has_channel = _has(c, "movements", "order_id")
    for r in _rows(c, "SELECT * FROM movements WHERE reason IN ('venda','devolucao') ORDER BY created_at, id"):
        if r["variant_id"] in variants:
            hist[r["variant_id"]].append(r)
    now = datetime.now(timezone.utc)
    for lid, var in variants.items():
        q_now = c.execute("SELECT qty FROM variants WHERE id = ?", (lid,)).fetchone()["qty"]
        rows = hist.get(lid, [])
        final_total = q_now + reserved_open.get(lid, 0)
        net = {"store": 0, "online": 0}
        mapped = []
        for r in rows:
            ch = "online" if (has_channel and r["order_id"]) else "store"
            net[ch] += -r["delta"]
            mapped.append((r, ch))
        init_store = max(0, net["store"])
        init_online = max(0, final_total + net["online"] + min(0, net["store"]))
        if init_online < 0:
            init_online = 0
        first = _dt(rows[0]["created_at"]) if rows else None
        prod_created = prods[c.execute("SELECT product_id FROM variants WHERE id = ?", (lid,)).fetchone()["product_id"]].created_at
        t0 = min([x for x in (first, prod_created) if x]) - timedelta(seconds=1)
        buckets = {}
        for ch_obj, init in ((store_ch, init_store), (online, init_online)):
            b = StockBucket(merchant_id=mid, variant_id=var.id, location_id=loc.id, channel_id=ch_obj.id, on_hand=0, reserved=0, version=1)
            session.add(b)
            session.flush()
            buckets[ch_obj.code] = b
            if init > 0:
                session.add(StockMovement(merchant_id=mid, variant_id=var.id, location_id=loc.id, channel_id=ch_obj.id, delta=init, reason="initial", note="Saldo importado do sistema antigo", idempotency_key=f"legacy:init:{lid}:{ch_obj.code}", created_at=t0))
                b.on_hand += init
        for r, ch in mapped:
            reason = "sale" if r["reason"] == "venda" else "return"
            price = r["unit_price_cents"] if r["unit_price_cents"] is not None else prods[c.execute("SELECT product_id FROM variants WHERE id = ?", (lid,)).fetchone()["product_id"]].price_cents
            cost = r["unit_cost_cents"] if r["unit_cost_cents"] is not None else 0
            session.add(StockMovement(merchant_id=mid, variant_id=var.id, location_id=loc.id, channel_id=(online if ch == "online" else store_ch).id, delta=r["delta"], reason=reason,
                                      ref_type="legacy_order" if r["order_id"] else "counter", ref_id=str(r["order_id"] or r["id"]), unit_price_cents=price, unit_cost_cents=cost, note=(r["note"] or "")[:200],
                                      idempotency_key=f"legacy:mv:{r['id']}", created_at=_dt(r["created_at"])))
            buckets[ch].on_hand += r["delta"]
            report["sales_rows"] += 1
        # sobra do balcão de vendas antigas: o que sobrou fica onde a regra manda (feito abaixo)
        session.flush()
    session.flush()

    # ------------------------------------------------------------ pedidos
    placeholder: Variant | None = None
    expiry_hours = p.reserve_hours
    inv_online_code = "online"
    for r in _rows(c, "SELECT * FROM orders ORDER BY id"):
        items = _rows(c, "SELECT * FROM order_items WHERE order_id = ? ORDER BY id", r["id"])
        events = _rows(c, "SELECT * FROM order_events WHERE order_id = ? ORDER BY id", r["id"])
        status = r["status"]
        k = r.keys()
        created = _dt(r["created_at"])
        reported = _dt(r["paid_reported_at"])
        paid_at = _dt(r["paid_at"])
        ck_status = {OPEN_STATUS: OPEN_STATUS, "cancelado": "cancelado"}.get(status, "pago")
        ck = Checkout(
            token=r["token"], status=ck_status, customer_name=r["customer_name"][:80], customer_phone=r["customer_phone"][:15], delivery=r["delivery"], cep=r["cep"], street=r["street"][:120], number=r["number"][:10],
            complement=(r["complement"] or "")[:80], neighborhood=r["neighborhood"][:80], city=(r["city"] if "city" in k else "")[:60], uf=(r["uf"] if "uf" in k else "")[:2],
            cep_checked=bool(r["cep_checked"]) if "cep_checked" in k else True, customer_note=(r["customer_note"] if "customer_note" in k else "")[:300],
            subtotal_cents=r["subtotal_cents"], shipping_cents=r["shipping_cents"], total_cents=r["total_cents"], created_at=created, paid_reported_at=reported,
            expires_at=(created + timedelta(hours=expiry_hours)) if (status == OPEN_STATUS and not reported and expiry_hours) else None,
        )
        session.add(ck)
        session.flush()
        o = Order(merchant_id=mid, checkout_id=ck.id, channel_id=online.id, delivery=r["delivery"], order_no=r["id"], status=status, subtotal_cents=r["subtotal_cents"], shipping_cents=r["shipping_cents"],
                  total_cents=r["total_cents"], commission_bps=0, platform_fee_cents=0, merchant_net_cents=r["total_cents"], created_at=created, paid_reported_at=reported, paid_at=paid_at)
        session.add(o)
        session.flush()
        for it in items:
            var = variants.get(it["variant_id"]) if it["variant_id"] else None
            if var is None:
                if placeholder is None:
                    ptype = next(iter(types.values()))
                    pp = Product(merchant_id=mid, type_id=ptype.id, code=codes.next_product_code(session, mid, ptype.code), name=REMOVED, active=False, published_online=False)
                    session.add(pp)
                    session.flush()
                    placeholder = Variant(product_id=pp.id, merchant_id=mid, sku=codes.unique_sku(session, mid, pp.code + "-X"), option1="Único", active=False)
                    session.add(placeholder)
                    session.flush()
                var = placeholder
            res_id = None
            if status == OPEN_STATUS and var is not placeholder:
                res = StockReservation(merchant_id=mid, bucket_id=session.scalar(sa.select(StockBucket.id).where(StockBucket.variant_id == var.id, StockBucket.channel_id == online.id)), qty=it["qty"],
                                       ref_type="checkout", ref_id=str(ck.id), expires_at=ck.expires_at)
                session.add(res)
                session.flush()
                b = session.scalar(sa.select(StockBucket).where(StockBucket.variant_id == var.id, StockBucket.channel_id == online.id))
                b.reserved += it["qty"]
                res_id = res.id
            session.add(OrderItem(order_id=o.id, merchant_id=mid, variant_id=var.id, reservation_id=res_id, sku=it["sku"][:40], product_name=it["name"][:120], option_label=it["option_label"][:80], option_name=it["option_name"][:30],
                                  photo=it["photo"][:255], qty=it["qty"], unit_price_cents=it["unit_price_cents"], unit_cost_cents=it["unit_cost_cents"]))
            report["order_items"] += 1
        for e in events:
            session.add(OrderEvent(order_id=o.id, merchant_id=mid, status=e["status"], actor=e["actor"], note=e["note"][:300], created_at=_dt(e["created_at"])))
        eta = None
        if "eta_date" in k and r["eta_date"]:
            try:
                eta = date.fromisoformat(r["eta_date"])
            except ValueError:
                eta = None
        session.add(Fulfillment(order_id=o.id, merchant_id=mid, courier=(r["courier"] if "courier" in k else "")[:60], eta_date=eta, eta_period=(r["eta_period"] if "eta_period" in k else "")[:12],
                                note=(r["customer_note"] if "customer_note" in k else "")[:300]))
        if "return_requested_at" in k and r["return_requested_at"]:
            session.add(ReturnRequest(order_id=o.id, merchant_id=mid, status="refunded" if status in ("devolvido",) else "requested", reason=(r["return_reason"] or "")[:300], requested_at=_dt(r["return_requested_at"])))
        code = ""
        if status == OPEN_STATUS and p.pix_key:
            try:
                code = pix.payload(p.pix_key, p.pix_name or p.store_name, p.city, r["total_cents"], f"PED{ck.id}")
            except ValueError:
                code = ""
        pay = Payment(checkout_id=ck.id, provider="manual_pix", amount_cents=r["total_cents"], status="confirmed" if paid_at else ("reported" if reported else "pending"), pix_payload=code, confirmed_at=paid_at, created_at=created)
        session.add(pay)
        session.flush()
        if paid_at and status not in ("cancelado",):
            session.add(PaymentSplit(payment_id=pay.id, order_id=o.id, merchant_id=mid, gross_cents=r["total_cents"], fee_cents=0, net_cents=r["total_cents"], status="refunded" if status == "devolvido" else "pending"))
        report["orders"] += 1
    session.flush()

    # ------------------------------------------------------------ aplica a regra de divisão ao saldo importado
    for var in variants.values():
        inv.rebalance_to_target(session, mid, var.id, loc.id, "online")
    session.flush()
    c.close()
    problems = inv.reconcile(session, mid)
    if problems:
        raise AppError(f"A conferência do estoque importado não fechou em {len(problems)} item(ns). Nada foi gravado.", 500)
    return dict(report)
