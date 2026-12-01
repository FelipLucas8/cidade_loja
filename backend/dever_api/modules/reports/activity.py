"""Relatório de ações em produtos: junta o livro-razão do estoque (entradas, vendas, ajustes...) com o histórico de
alterações do cadastro (preço, nome, fotos...) em uma lista só, com filtros, e exporta para Excel ou CSV."""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core.timez import LOCAL_TZ, local_today, to_local
from ..catalog.models import Product, ProductType, Variant
from ..catalog.service import list_types, variant_label
from ..inventory.models import StockMovement
from ..merchants.models import Channel, Membership, User
from ..system.models import AuditLog

CHANNEL_NAMES = {"store": "Loja física", "online": "Loja online"}

# código -> (grupo, nome mostrado). O código leva o tipo da fonte: "stock." vem do estoque, "catalog." do cadastro.
ACTIONS: dict[str, tuple[str, str]] = {
    "stock.initial": ("Estoque", "Estoque inicial"),
    "stock.purchase": ("Estoque", "Entrada de mercadoria"),
    "stock.adjustment": ("Estoque", "Ajuste de estoque"),
    "stock.count": ("Estoque", "Contagem"),
    "stock.sale": ("Estoque", "Venda"),
    "stock.return": ("Estoque", "Devolução"),
    "stock.reallocation": ("Estoque", "Remanejamento manual entre canais"),
    "stock.rebalance": ("Estoque", "Ajuste automático entre canais"),
    "stock.transfer_in": ("Estoque", "Transferência (entrada)"),
    "stock.transfer_out": ("Estoque", "Transferência (saída)"),
    "stock.damage": ("Estoque", "Perda ou avaria"),
    "catalog.created": ("Cadastro", "Produto cadastrado"),
    "catalog.updated": ("Cadastro", "Produto alterado"),
    "catalog.variant_added": ("Cadastro", "Opção adicionada"),
    "catalog.variant_updated": ("Cadastro", "Opção alterada"),
    "catalog.photo_added": ("Cadastro", "Foto adicionada"),
    "catalog.photo_deleted": ("Cadastro", "Foto removida"),
    "catalog.photo_main": ("Cadastro", "Foto principal trocada"),
}
FIELD_LABELS = {"name": "Nome", "type_id": "Tipo", "category": "Categoria", "brand": "Marca", "supplier": "Fornecedor", "description": "Descrição", "price_cents": "Preço", "compare_at_cents": "Preço original (riscado)", "cost_cents": "Custo",
                "low_stock_threshold": "Alerta de estoque baixo", "published_online": "Na loja online", "active": "Ativo", "barcode": "Código de barras",
                "nome": "Nome", "preço": "Preço", "custo": "Custo", "opções": "Opções", "sku": "SKU", "opção": "Opção", "qtd": "Quantidade inicial"}
MONEY_FIELDS = {"price_cents", "compare_at_cents", "cost_cents", "preço", "custo"}
BOOL_FIELDS = {"published_online", "active"}
MAX_EXPORT = 50_000
MANUAL_NOTE = "remanejamento manual"  # as outras mudanças de balde (rebalanceamento, venda no balcão) são automáticas e só aparecem se pedidas


@dataclass
class Filters:
    date_from: date | None = None
    date_to: date | None = None
    q: str = ""
    product_id: int | None = None
    category: str = ""
    type_id: int | None = None
    channel: str = ""
    actions: list[str] = field(default_factory=list)
    user_id: int | None = None

    def describe(self, session: Session, merchant_id: int) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        out.append(("Período", f"{self.date_from.strftime('%d/%m/%Y') if self.date_from else 'início'} a {self.date_to.strftime('%d/%m/%Y') if self.date_to else 'hoje'}"))
        if self.q:
            out.append(("Busca", self.q))
        if self.product_id:
            p = session.get(Product, self.product_id)
            out.append(("Produto", f"{p.code} {p.name}" if p and p.merchant_id == merchant_id else str(self.product_id)))
        if self.category:
            out.append(("Categoria", self.category))
        if self.type_id:
            t = session.get(ProductType, self.type_id)
            out.append(("Tipo de produto", t.name if t else str(self.type_id)))
        if self.channel:
            out.append(("Canal", CHANNEL_NAMES.get(self.channel, self.channel)))
        if self.actions:
            out.append(("Ações", ", ".join(ACTIONS[a][1] for a in self.actions if a in ACTIONS)))
        if self.user_id:
            u = session.get(User, self.user_id)
            out.append(("Responsável", u.name if u else str(self.user_id)))
        return out


def _bounds(f: Filters):
    start = datetime.combine(f.date_from, time.min, tzinfo=LOCAL_TZ) if f.date_from else None
    end = datetime.combine(f.date_to + timedelta(days=1), time.min, tzinfo=LOCAL_TZ) if f.date_to else None
    return start, end


def _like(text: str) -> str:
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _product_filters(f: Filters, merchant_id: int) -> list:
    conds = [Product.merchant_id == merchant_id]
    if f.product_id:
        conds.append(Product.id == f.product_id)
    if f.category:
        conds.append(Product.category == f.category)
    if f.type_id:
        conds.append(Product.type_id == f.type_id)
    return conds


def _wanted(f: Filters, prefix: str) -> list[str] | None:
    """None = sem filtro de ação; lista = só estas ações (pode vir vazia, e aí a fonte inteira fica de fora)."""
    if not f.actions:
        return None
    return [a.split(".", 1)[1] for a in f.actions if a.startswith(prefix)]


def _stock_query(f: Filters, merchant_id: int):
    conds = _product_filters(f, merchant_id) + [StockMovement.merchant_id == merchant_id]
    start, end = _bounds(f)
    if start:
        conds.append(StockMovement.created_at >= start)
    if end:
        conds.append(StockMovement.created_at < end)
    if f.channel:
        conds.append(Channel.code == f.channel)
    if f.user_id:
        conds.append(StockMovement.actor_user_id == f.user_id)
    if f.q:
        like = _like(f.q.strip())
        conds.append(sa.or_(Product.name.ilike(like, escape="\\"), Product.code.ilike(like, escape="\\"), Variant.sku.ilike(like, escape="\\")))
    manual = sa.and_(StockMovement.reason == "reallocation", StockMovement.note == MANUAL_NOTE)
    auto = sa.and_(StockMovement.reason == "reallocation", StockMovement.note != MANUAL_NOTE)
    reasons = _wanted(f, "stock.")
    if reasons is None:
        conds.append(sa.not_(auto))  # sem filtro de ação, o vai e vem automático entre canais fica de fora
    else:
        plain = [r for r in reasons if r not in ("reallocation", "rebalance")]
        parts = [StockMovement.reason.in_(plain)] if plain else []
        if "reallocation" in reasons:
            parts.append(manual)
        if "rebalance" in reasons:
            parts.append(auto)
        conds.append(sa.or_(*parts) if parts else sa.false())
    return sa.select(StockMovement, Variant, Product, Channel.code).join(Variant, Variant.id == StockMovement.variant_id).join(Product, Product.id == Variant.product_id).join(Channel, Channel.id == StockMovement.channel_id).where(*conds)


def _catalog_query(f: Filters, merchant_id: int):
    conds = _product_filters(f, merchant_id) + [AuditLog.merchant_id == merchant_id, AuditLog.entity == "product"]
    start, end = _bounds(f)
    if start:
        conds.append(AuditLog.created_at >= start)
    if end:
        conds.append(AuditLog.created_at < end)
    if f.channel:  # ações de cadastro não pertencem a um canal
        conds.append(sa.false())
    if f.user_id:
        conds.append(AuditLog.actor_user_id == f.user_id)
    if f.q:
        like = _like(f.q.strip())
        conds.append(sa.or_(Product.name.ilike(like, escape="\\"), Product.code.ilike(like, escape="\\")))
    acts = _wanted(f, "catalog.")
    if acts is not None:
        conds.append(AuditLog.action.in_(acts or ["-"]))
    return sa.select(AuditLog, Product).join(Product, sa.cast(Product.id, sa.Unicode(40)) == AuditLog.entity_id).where(*conds)


def _fmt_value(key: str, value) -> str:
    if value is None or value == "":
        return "vazio"
    if key in MONEY_FIELDS and isinstance(value, (int, float)):
        return f"R$ {value / 100:.2f}".replace(".", ",")
    if key in BOOL_FIELDS:
        return "sim" if value else "não"
    if key == "description":
        return "(texto)"
    return str(value)


def _detail(action: str, raw: str) -> str:
    try:
        ch = json.loads(raw or "{}")
    except ValueError:
        return ""
    parts = []
    for k, val in ch.items():
        label = FIELD_LABELS.get(k, k)
        if isinstance(val, list) and len(val) == 2:
            parts.append(f"{label}: {_fmt_value(k, val[0])} → {_fmt_value(k, val[1])}")
        else:
            parts.append(f"{label}: {_fmt_value(k, val)}")
    return "; ".join(parts)


def _user_names(session: Session, ids: set) -> dict[int, str]:
    ids = {i for i in ids if i}
    return {u.id: u.name for u in session.scalars(sa.select(User).where(User.id.in_(ids)))} if ids else {}


def rows(session: Session, merchant_id: int, f: Filters, *, limit: int = 100, offset: int = 0) -> tuple[list[dict], int]:
    """Linhas do relatório da mais nova para a mais antiga, e o total que bate com os filtros."""
    need = offset + limit
    sq, cq = _stock_query(f, merchant_id), _catalog_query(f, merchant_id)
    total = (session.scalar(sa.select(sa.func.count()).select_from(sq.with_only_columns(StockMovement.id).subquery())) or 0) + (session.scalar(sa.select(sa.func.count()).select_from(cq.with_only_columns(AuditLog.id).subquery())) or 0)
    merged: list[tuple[datetime, int, str, tuple]] = []
    for m, var, p, ch in session.execute(sq.order_by(StockMovement.created_at.desc(), StockMovement.id.desc()).limit(need)):
        merged.append((m.created_at, m.id, "s", (m, var, p, ch)))
    for a, p in session.execute(cq.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(need)):
        merged.append((a.created_at, a.id, "c", (a, p)))
    merged.sort(key=lambda t: (t[0], t[1]), reverse=True)
    page = merged[offset:offset + limit]
    users = _user_names(session, {(t[3][0].actor_user_id) for t in page})
    types = {t.id: t.name for t in session.scalars(sa.select(ProductType))}
    out = []
    for at, _id, kind, data in page:
        if kind == "s":
            m, var, p, ch = data
            code = "stock.rebalance" if m.reason == "reallocation" and m.note != MANUAL_NOTE else f"stock.{m.reason}"
            price = m.unit_price_cents if m.unit_price_cents is not None else (p.price_cents if m.reason == "sale" else None)
            cost = m.unit_cost_cents if m.unit_cost_cents is not None else (p.cost_cents if m.reason == "sale" else None)
            value = -m.delta * price if price is not None and (m.reason == "sale" or (m.reason == "return" and m.unit_price_cents is not None)) else None
            out.append({"id": f"m{m.id}", "kind": "stock", "at": m.created_at.isoformat(), "at_label": to_local(m.created_at).strftime("%d/%m/%Y %H:%M"), "action": code, "action_label": ACTIONS.get(code, ("", m.reason))[1],
                        "product_id": p.id, "code": p.code, "product": p.name, "category": p.category, "type": types.get(p.type_id, ""), "option": variant_label(var), "sku": var.sku, "channel": ch, "channel_label": CHANNEL_NAMES.get(ch, ch),
                        "qty": m.delta, "unit_price_cents": price, "unit_cost_cents": cost, "value_cents": value, "user": users.get(m.actor_user_id, ""), "detail": m.note})
        else:
            a, p = data
            code = f"catalog.{a.action}"
            out.append({"id": f"a{a.id}", "kind": "catalog", "at": a.created_at.isoformat(), "at_label": to_local(a.created_at).strftime("%d/%m/%Y %H:%M"), "action": code, "action_label": ACTIONS.get(code, ("", a.action))[1],
                        "product_id": p.id, "code": p.code, "product": p.name, "category": p.category, "type": types.get(p.type_id, ""), "option": "", "sku": "", "channel": "", "channel_label": "",
                        "qty": None, "unit_price_cents": None, "unit_cost_cents": None, "value_cents": None, "user": users.get(a.actor_user_id, ""), "detail": _detail(a.action, a.changes)})
    return out, int(total)


def summary(session: Session, merchant_id: int, f: Filters) -> dict:
    """Totais do período filtrado: quantas ações de cada tipo, peças que entraram e saíram, e a receita das vendas."""
    sq = _stock_query(f, merchant_id).with_only_columns(StockMovement.reason).subquery()
    per_action: dict[str, int] = {}
    sq = _stock_query(f, merchant_id).with_only_columns(StockMovement.reason, StockMovement.note).subquery()
    auto_case = sa.case((sa.and_(sq.c.reason == "reallocation", sq.c.note != MANUAL_NOTE), "rebalance"), else_=sq.c.reason)
    for code, n in session.execute(sa.select(auto_case, sa.func.count()).group_by(auto_case)):
        per_action[f"stock.{code}"] = int(n)
    cq = _catalog_query(f, merchant_id).with_only_columns(AuditLog.action).subquery()
    for action, n in session.execute(sa.select(cq.c.action, sa.func.count()).group_by(cq.c.action)):
        per_action[f"catalog.{action}"] = int(n)
    m = StockMovement
    ins, outs = session.execute(_stock_query(f, merchant_id).with_only_columns(sa.func.coalesce(sa.func.sum(sa.case((m.delta > 0, m.delta), else_=0)), 0), sa.func.coalesce(sa.func.sum(sa.case((m.delta < 0, -m.delta), else_=0)), 0)).where(m.reason != "reallocation")).one()
    sold_q = _stock_query(f, merchant_id).where(m.reason == "sale").with_only_columns(sa.func.coalesce(sa.func.sum(-m.delta * sa.func.coalesce(m.unit_price_cents, Product.price_cents)), 0), sa.func.coalesce(sa.func.sum(-m.delta), 0))
    revenue, units = session.execute(sold_q).one()
    return {"per_action": [{"action": k, "label": ACTIONS.get(k, ("", k))[1], "count": v} for k, v in sorted(per_action.items(), key=lambda kv: -kv[1])],
            "pieces_in": int(ins), "pieces_out": int(outs), "sold_units": int(units or 0), "sold_cents": int(revenue or 0)}


def options(session: Session, merchant_id: int) -> dict:
    cats = [c for c in session.scalars(sa.select(Product.category).where(Product.merchant_id == merchant_id, Product.category != "").distinct().order_by(Product.category))]
    users = [{"id": u.id, "name": u.name} for u in session.scalars(sa.select(User).join(Membership, Membership.user_id == User.id).where(Membership.merchant_id == merchant_id).order_by(User.name))]
    return {"categories": cats, "types": [{"id": t["id"], "name": t["name"]} for t in list_types(session, merchant_id)], "users": users,
            "channels": [{"code": k, "name": v} for k, v in CHANNEL_NAMES.items()], "actions": [{"code": k, "group": g, "name": n} for k, (g, n) in ACTIONS.items()],
            "today": local_today().isoformat()}


# ------------------------------------------------------------------ exportação
HEADER = ["Data e hora", "Ação", "Código", "Produto", "Categoria", "Opção", "SKU", "Canal", "Quantidade", "Preço unitário (R$)", "Custo unitário (R$)", "Valor (R$)", "Responsável", "Detalhes"]


def _export_rows(session: Session, merchant_id: int, f: Filters) -> tuple[list[dict], int]:
    items, total = rows(session, merchant_id, f, limit=MAX_EXPORT)
    return items, total


def _cells(r: dict) -> list:
    money = lambda c: None if c is None else round(c / 100, 2)  # noqa: E731
    return [r["at_label"], r["action_label"], r["code"], r["product"], r["category"], r["option"], r["sku"], r["channel_label"], r["qty"], money(r["unit_price_cents"]), money(r["unit_cost_cents"]), money(r["value_cents"]), r["user"], r["detail"]]


def to_csv(session: Session, merchant_id: int, f: Filters) -> str:
    items, _ = _export_rows(session, merchant_id, f)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow(HEADER)
    for r in items:
        w.writerow(["" if c is None else (f"{c:.2f}".replace(".", ",") if isinstance(c, float) else c) for c in _cells(r)])
    return "﻿" + buf.getvalue()


def to_xlsx(session: Session, merchant_id: int, f: Filters) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    items, total = _export_rows(session, merchant_id, f)
    wb = Workbook()
    ws = wb.active
    ws.title = "Ações em produtos"
    ws.append(HEADER)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="222222")
        c.alignment = Alignment(vertical="center", wrap_text=True)
    for r in items:
        ws.append(_cells(r))
    widths = [17, 24, 20, 32, 16, 14, 18, 13, 11, 14, 14, 13, 16, 60]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        row[8].number_format = '0;[Red]-0'
        for i in (9, 10, 11):
            row[i].number_format = '#,##0.00'
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(HEADER))}{max(ws.max_row, 2)}"
    info = wb.create_sheet("Filtros usados")
    info.append(["Relatório", "Ações em produtos (estoque e cadastro)"])
    info.append(["Gerado em", to_local(datetime.now(LOCAL_TZ)).strftime("%d/%m/%Y %H:%M")])
    for k, v in f.describe(session, merchant_id):
        info.append([k, v])
    info.append(["Linhas", len(items)])
    if total > len(items):
        info.append(["Atenção", f"Há {total} linhas nesses filtros; este arquivo traz as {len(items)} mais recentes. Reduza o período para ver as outras."])
    info.column_dimensions["A"].width = 18
    info.column_dimensions["B"].width = 90
    for c in info["A"]:
        c.font = Font(bold=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
