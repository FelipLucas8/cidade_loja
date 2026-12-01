"""Códigos dos produtos e das opções: produto = prefixo do tipo + número (ROU-0001), opção = código do produto + opção (ROU-0001-M)."""
from __future__ import annotations

import re
import unicodedata

import sqlalchemy as sa
from sqlalchemy.orm import Session


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]+", "", t)[:8]


def next_product_code(session: Session, merchant_id: int, prefix: str) -> str:
    from ..modules.catalog.models import Product

    biggest = 0
    for (code,) in session.execute(sa.select(Product.code).where(Product.merchant_id == merchant_id, Product.code.like(prefix + "-%"))):
        m = re.fullmatch(re.escape(prefix) + r"-(\d+)", code)
        if m:
            biggest = max(biggest, int(m.group(1)))
    return f"{prefix}-{biggest + 1:04d}"


def make_sku(product_code: str, o1: str, o2: str = "") -> str:
    base = f"{product_code}-{slug(o1) or 'U'}"
    return base + (f"-{slug(o2)}" if slug(o2) else "")


def unique_sku(session: Session, merchant_id: int, base: str) -> str:
    from ..modules.catalog.models import Variant

    taken = set(session.scalars(sa.select(Variant.sku).where(Variant.merchant_id == merchant_id, Variant.sku.like(base + "%"))))
    sku, n = base, 2
    while sku in taken:
        sku, n = f"{base}-{n}", n + 1
    return sku


def unique_type_code(session: Session, merchant_id: int, name: str) -> str:
    from ..modules.catalog.models import ProductType

    base = (slug(name)[:3] or "OUT").ljust(3, "X")
    taken = set(session.scalars(sa.select(ProductType.code).where(ProductType.merchant_id == merchant_id)))
    if base not in taken:
        return base
    for d in range(2, 100):
        cand = base[: 3 - len(str(d))] + str(d)
        if cand not in taken:
            return cand
    raise ValueError("Não há mais códigos livres para novos tipos.")
