"""Catálogo: tipos, produtos, variações (SKU) e fotos, com as peças em estoque de cada canal."""
from __future__ import annotations

import uuid
from datetime import timedelta
from pathlib import Path

import re

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core import codes
from ...core import validators as v
from ...core.db import utcnow
from ...core.errors import AppError, ConflictError, NotFoundError
from ...lib import images
from ..inventory import service as inv
from ..system.service import audit
from ..merchants.models import Location, Merchant, MerchantProfile
from .models import Product, ProductPhoto, ProductType, Variant

AUDITED = ("name", "type_id", "category", "brand", "supplier", "description", "price_cents", "compare_at_cents", "cost_cents", "low_stock_threshold", "published_online", "active")
LOW_PIECES = 3  # "Últimas peças" na vitrine
NEW_DAYS = 14


# ------------------------------------------------------------------ tipos
def type_dict(t: ProductType) -> dict:
    return {"id": t.id, "name": t.name, "code": t.code, "label1": t.label1, "label2": t.label2}


def list_types(session: Session, merchant_id: int) -> list[dict]:
    rows = session.scalars(sa.select(ProductType).where(sa.or_(ProductType.merchant_id == merchant_id, ProductType.merchant_id.is_(None))).order_by(ProductType.id))
    used = dict(session.execute(sa.select(Product.type_id, sa.func.count(Product.id)).where(Product.merchant_id == merchant_id).group_by(Product.type_id)).all())
    return [{**type_dict(t), "products": int(used.get(t.id, 0))} for t in rows]


def caption(session: Session, merchant_id: int, product_id: int) -> dict:
    """Legenda pronta para o Instagram, com o que está disponível agora."""
    p = _own(session, merchant_id, product_id)
    prof = session.get(MerchantProfile, merchant_id)
    t = session.get(ProductType, p.type_id)
    vs = [x for x in _sorted_variants(_variants(session, [p.id], only_active=True).get(p.id, []))]
    lv = inv.levels(session, merchant_id, [x.id for x in vs])
    free = [(x, sum(inv.level_of(lv, x.id, c)[0] for c in ("store", "online"))) for x in vs]
    opts = ", ".join(x.option1 + (f" {x.option2}" if x.option2 else "") for x, q in free if q > 0)
    total = sum(q for _, q in free)
    link = f"{prof.public_url}/p/{p.id}" if prof.public_url else ""
    price = f"R$ {p.price_cents // 100:,}".replace(",", ".") + f",{p.price_cents % 100:02d}"
    lines = [p.name]
    if p.description:
        lines += ["", p.description]
    money = lambda c: f"R$ {c // 100:,}".replace(",", ".") + f",{c % 100:02d}"
    lines += ["", f"De {money(p.compare_at_cents)} por {price}" if list_price(p) else f"Valor: {price}"]
    if opts:
        lines.append(f"{t.label1}{'s' if not t.label1.endswith('s') else ''} disponíveis: {opts}")
        if total <= 5:
            lines.append(f"Poucas unidades: restam {total}.")
    else:
        lines.append("Esgotado por enquanto.")
    lines += ["", f"Para comprar: {link}" if link else "Para comprar: link na bio.", ""]
    city = re.sub(r"\W", "", prof.city.lower())
    tags = ["#comerciolocal", "#" + (re.sub(r"\W", "", t.name.lower()) or "loja")]
    if p.category:
        tags.insert(0, "#" + re.sub(r"\W", "", p.category.lower()))
    if city:
        tags.append(f"#{city}")
    lines.append(" ".join(tags))
    return {"text": "\n".join(lines), "has_link": bool(link)}


def create_type(session: Session, merchant_id: int, name: str, label1: str, label2: str) -> dict:
    name = v.clean_text(name, 60)
    if session.scalar(sa.select(ProductType.id).where(ProductType.merchant_id == merchant_id, sa.func.lower(ProductType.name) == name.lower())):
        raise ConflictError("Já existe um tipo com esse nome.")
    t = ProductType(merchant_id=merchant_id, name=name, code=codes.unique_type_code(session, merchant_id, name), label1=v.clean_text(label1, 30) or "Tamanho", label2=v.clean_text(label2, 30))
    session.add(t)
    session.flush()
    return type_dict(t)


def _type(session: Session, merchant_id: int, type_id: int) -> ProductType:
    t = session.get(ProductType, type_id)
    if t is None or t.merchant_id not in (merchant_id, None):
        raise AppError("Tipo de produto inválido.", 422)
    return t


# ------------------------------------------------------------------ helpers
def default_location(session: Session, merchant_id: int) -> Location:
    loc = session.scalar(sa.select(Location).where(Location.merchant_id == merchant_id, Location.active.is_(True)).order_by(Location.is_default.desc(), Location.id))
    if loc is None:
        raise AppError("A loja não tem um lugar de estoque cadastrado.", 500)
    return loc


def media_url(name: str) -> str:
    return f"/media/{name}" if name else ""


def variant_label(var: Variant) -> str:
    return var.option1 + (f" / {var.option2}" if var.option2 else "")


def effective_price(p: Product, var: Variant) -> int:
    return var.price_cents if var.price_cents is not None else p.price_cents


def list_price(p: Product, var: Variant | None = None) -> int | None:
    """Preço "de" (riscado) que vale para esta opção. Opção com preço próprio não tem desconto."""
    c = p.compare_at_cents
    if not c or c <= p.price_cents or (var is not None and var.price_cents is not None):
        return None
    return c


def discount_pct(price: int, compare_at: int | None) -> int:
    return max(1, round((1 - price / compare_at) * 100)) if compare_at and compare_at > price else 0


def _check_compare_at(price: int, compare_at: int | None) -> None:
    if compare_at is not None and compare_at <= price:
        raise AppError("O preço original (riscado) precisa ser maior que o preço de venda.", 422)


def effective_cost(p: Product, var: Variant) -> int:
    return var.cost_cents if var.cost_cents is not None else p.cost_cents


def _photos(session: Session, product_ids: list[int]) -> dict[int, list[ProductPhoto]]:
    out: dict[int, list[ProductPhoto]] = {}
    if not product_ids:
        return out
    for ph in session.scalars(sa.select(ProductPhoto).where(ProductPhoto.product_id.in_(product_ids)).order_by(ProductPhoto.position, ProductPhoto.id)):
        out.setdefault(ph.product_id, []).append(ph)
    return out


def _variants(session: Session, product_ids: list[int], only_active: bool = False) -> dict[int, list[Variant]]:
    out: dict[int, list[Variant]] = {}
    if not product_ids:
        return out
    q = sa.select(Variant).where(Variant.product_id.in_(product_ids)).order_by(Variant.position, Variant.id)
    if only_active:
        q = q.where(Variant.active.is_(True))
    for var in session.scalars(q):
        out.setdefault(var.product_id, []).append(var)
    return out


def _sorted_variants(vs: list[Variant]) -> list[Variant]:
    return sorted(vs, key=lambda x: (v.size_key(x.option1), x.option2.lower()))


# ------------------------------------------------------------------ admin
def admin_product_dict(session: Session, p: Product, *, variants: list[Variant], photos: list[ProductPhoto], lv: dict, ptype: ProductType | None, low_default: int, full: bool = False) -> dict:
    store = sum(inv.level_of(lv, x.id, "store")[0] for x in variants if x.active)
    online = sum(inv.level_of(lv, x.id, "online")[0] for x in variants if x.active)
    reserved = sum(inv.level_of(lv, x.id, "online")[1] + inv.level_of(lv, x.id, "store")[1] for x in variants if x.active)
    total = store + online
    threshold = p.low_stock_threshold if p.low_stock_threshold is not None else low_default
    d = {
        "id": p.id, "code": p.code, "name": p.name, "category": p.category, "brand": p.brand, "supplier": p.supplier,
        "price_cents": p.price_cents, "compare_at_cents": list_price(p), "discount_pct": discount_pct(p.price_cents, list_price(p)), "cost_cents": p.cost_cents, "active": p.active, "published_online": p.published_online,
        "type": type_dict(ptype) if ptype else None, "photo": media_url(photos[0].main_path) if photos else "",
        "stock": {"total": total, "store": store, "online": online, "reserved": reserved}, "low": total <= threshold, "low_threshold": threshold,
        "variants_count": len([x for x in variants if x.active]),
    }
    if full:
        d.update(description=p.description, low_stock_threshold=p.low_stock_threshold, created_at=p.created_at.isoformat())
        d["photos"] = [{"id": ph.id, "url": media_url(ph.main_path), "original": media_url(ph.original_path)} for ph in photos]
        d["variants"] = []
        for x in _sorted_variants(variants):
            so, sr = inv.level_of(lv, x.id, "store")
            oo, orr = inv.level_of(lv, x.id, "online")
            d["variants"].append({
                "id": x.id, "sku": x.sku, "option1": x.option1, "option2": x.option2, "label": variant_label(x), "barcode": x.barcode, "active": x.active,
                "price_cents": effective_price(p, x), "price_override": x.price_cents is not None,
                "store": {"on_hand": so, "reserved": sr}, "online": {"on_hand": oo, "reserved": orr}, "total": so + oo,
            })
    return d


def list_admin(session: Session, merchant_id: int, *, q: str = "", status: str = "", low: bool = False, limit: int = 200, offset: int = 0) -> dict:
    prof = session.get(MerchantProfile, merchant_id)
    qq = sa.select(Product).where(Product.merchant_id == merchant_id)
    if q:
        like = f"%{q.strip().lower()}%"
        qq = qq.where(sa.or_(sa.func.lower(Product.name).like(like), sa.func.lower(Product.code).like(like), sa.func.lower(Product.category).like(like), sa.func.lower(Product.brand).like(like)))
    if status == "active":
        qq = qq.where(Product.active.is_(True))
    elif status == "inactive":
        qq = qq.where(Product.active.is_(False))
    qq = qq.order_by(Product.id.desc())
    prods = list(session.scalars(qq))
    ids = [p.id for p in prods]
    vs, phs = _variants(session, ids), _photos(session, ids)
    lv = inv.levels(session, merchant_id, [x.id for g in vs.values() for x in g])
    types = {t.id: t for t in session.scalars(sa.select(ProductType).where(sa.or_(ProductType.merchant_id == merchant_id, ProductType.merchant_id.is_(None))))}
    items = [admin_product_dict(session, p, variants=vs.get(p.id, []), photos=phs.get(p.id, []), lv=lv, ptype=types.get(p.type_id), low_default=prof.low_stock_default) for p in prods]
    if low:
        items = [i for i in items if i["low"] and i["active"]]
    total = len(items)
    return {"total": total, "items": items[offset: offset + limit]}


def get_admin(session: Session, merchant_id: int, product_id: int) -> dict:
    p = _own(session, merchant_id, product_id)
    prof = session.get(MerchantProfile, merchant_id)
    vs, phs = _variants(session, [p.id]), _photos(session, [p.id])
    lv = inv.levels(session, merchant_id, [x.id for x in vs.get(p.id, [])])
    return admin_product_dict(session, p, variants=vs.get(p.id, []), photos=phs.get(p.id, []), lv=lv, ptype=session.get(ProductType, p.type_id), low_default=prof.low_stock_default, full=True)


def log(session: Session, merchant_id: int, user_id: int | None, product_id: int, action: str, changes: dict | None = None) -> None:
    """Registra no histórico (audit_log) o que foi feito no produto. A tela de relatórios lê daqui."""
    audit(session, merchant_id=merchant_id, entity="product", entity_id=product_id, action=action, changes=changes, actor_user_id=user_id)


def _own(session: Session, merchant_id: int, product_id: int) -> Product:
    p = session.get(Product, product_id)
    if p is None or p.merchant_id != merchant_id:
        raise NotFoundError("Produto não encontrado.")
    return p


def _add_variant(session: Session, p: Product, ptype: ProductType, o1: str, o2: str, qty: int, barcode: str, user_id: int | None, position: int) -> Variant:
    o1, o2 = v.clean_text(o1, 40), v.clean_text(o2, 40)
    if not o1:
        o1 = "Único"
    sku = codes.unique_sku(session, p.merchant_id, codes.make_sku(p.code, o1, o2))
    bc = v.digits(barcode)
    if bc and len(bc) not in (8, 12, 13, 14):
        raise AppError("O código de barras precisa ter 8, 12, 13 ou 14 números.", 422)
    var = Variant(product_id=p.id, merchant_id=p.merchant_id, sku=sku, option1=o1, option2=o2, barcode=bc, position=position)
    session.add(var)
    session.flush()
    if qty > 0:
        loc = default_location(session, p.merchant_id)
        inv.receive(session, p.merchant_id, var.id, loc.id, qty, reason="initial", unit_cost_cents=p.cost_cents, actor_user_id=user_id, note="Estoque inicial")
    return var


def create_product(session: Session, merchant_id: int, user_id: int | None, data: dict) -> dict:
    ptype = _type(session, merchant_id, data["type_id"])
    _check_compare_at(data["price_cents"], data.get("compare_at_cents"))
    seen: set[tuple[str, str]] = set()
    rows = data.get("variants") or []
    if not rows:
        rows = [{"option1": "Único", "option2": "", "qty": 0, "barcode": ""}]
    for r in rows:
        key = (v.clean_text(r["option1"], 40).lower() or "único", v.clean_text(r.get("option2", ""), 40).lower())
        if key in seen:
            raise AppError("Há opções repetidas na lista. Cada combinação só pode aparecer uma vez.", 422)
        seen.add(key)
    p = Product(
        merchant_id=merchant_id, type_id=ptype.id, code=codes.next_product_code(session, merchant_id, ptype.code),
        name=v.clean_text(data["name"], 120), description=(data.get("description") or "").strip()[:3000], category=v.clean_text(data.get("category"), 80),
        brand=v.clean_text(data.get("brand"), 80), supplier=v.clean_text(data.get("supplier"), 80), price_cents=data["price_cents"], compare_at_cents=data.get("compare_at_cents"), cost_cents=data.get("cost_cents", 0),
        low_stock_threshold=data.get("low_stock_threshold"), published_online=data.get("published_online", True), active=data.get("active", True),
    )
    session.add(p)
    session.flush()
    for i, r in enumerate(rows):
        _add_variant(session, p, ptype, r["option1"], r.get("option2", ""), int(r.get("qty", 0)), r.get("barcode", ""), user_id, i)
    log(session, merchant_id, user_id, p.id, "created", {"nome": p.name, "preço": p.price_cents, "custo": p.cost_cents, "opções": len(rows)})
    return get_admin(session, merchant_id, p.id)


def update_product(session: Session, merchant_id: int, product_id: int, data: dict, user_id: int | None = None) -> dict:
    p = _own(session, merchant_id, product_id)
    before = {k: getattr(p, k) for k in AUDITED}
    if data.get("type_id") and data["type_id"] != p.type_id:
        p.type_id = _type(session, merchant_id, data["type_id"]).id  # o código do produto não muda
    for k, lim in (("name", 120), ("category", 80), ("brand", 80), ("supplier", 80)):
        if data.get(k) is not None:
            setattr(p, k, v.clean_text(data[k], lim))
    if data.get("description") is not None:
        p.description = data["description"].strip()[:3000]
    for k in ("price_cents", "cost_cents", "published_online", "active"):
        if data.get(k) is not None:
            setattr(p, k, data[k])
    if data.get("clear_compare_at"):
        p.compare_at_cents = None
    elif data.get("compare_at_cents") is not None:
        _check_compare_at(p.price_cents, data["compare_at_cents"])
        p.compare_at_cents = data["compare_at_cents"]
    elif p.compare_at_cents is not None and p.compare_at_cents <= p.price_cents:
        p.compare_at_cents = None  # o preço de venda passou do antigo "de": a promoção acabou
    if data.get("clear_threshold"):
        p.low_stock_threshold = None
    elif data.get("low_stock_threshold") is not None:
        p.low_stock_threshold = data["low_stock_threshold"]
    session.flush()
    diff = {k: [before[k], getattr(p, k)] for k in AUDITED if before[k] != getattr(p, k)}
    if diff:
        log(session, merchant_id, user_id, p.id, "updated", diff)
    return get_admin(session, merchant_id, p.id)


def add_variant(session: Session, merchant_id: int, user_id: int | None, product_id: int, data: dict) -> dict:
    p = _own(session, merchant_id, product_id)
    ptype = session.get(ProductType, p.type_id)
    existing = list(session.scalars(sa.select(Variant).where(Variant.product_id == p.id)))
    o1, o2 = v.clean_text(data.get("option1"), 40) or "Único", v.clean_text(data.get("option2"), 40)
    if any(x.option1.lower() == o1.lower() and x.option2.lower() == o2.lower() for x in existing):
        raise ConflictError("Essa opção já existe nesse produto.")
    var = _add_variant(session, p, ptype, o1, o2, int(data.get("qty", 0)), data.get("barcode", ""), user_id, len(existing))
    log(session, merchant_id, user_id, p.id, "variant_added", {"sku": var.sku, "opção": variant_label(var), "qtd": int(data.get("qty", 0))})
    return get_admin(session, merchant_id, p.id)


def update_variant(session: Session, merchant_id: int, variant_id: int, data: dict, user_id: int | None = None) -> dict:
    var = session.get(Variant, variant_id)
    if var is None or var.merchant_id != merchant_id:
        raise NotFoundError("Opção não encontrada.")
    before = {"price_cents": var.price_cents, "barcode": var.barcode, "active": var.active}
    if data.get("clear_price"):
        var.price_cents = None
    elif data.get("price_cents") is not None:
        var.price_cents = data["price_cents"]
    if data.get("barcode") is not None:
        bc = v.digits(data["barcode"])
        if bc and len(bc) not in (8, 12, 13, 14):
            raise AppError("O código de barras precisa ter 8, 12, 13 ou 14 números.", 422)
        var.barcode = bc
    if data.get("active") is not None:
        var.active = data["active"]
    session.flush()
    diff = {k: [b, getattr(var, k)] for k, b in before.items() if b != getattr(var, k)}
    if diff:
        log(session, merchant_id, user_id, var.product_id, "variant_updated", {"sku": var.sku, **diff})
    return get_admin(session, merchant_id, var.product_id)


# ------------------------------------------------------------------ fotos
def add_photo(session: Session, merchant_id: int, product_id: int, data: bytes, media_dir: Path, user_id: int | None = None) -> dict:
    p = _own(session, merchant_id, product_id)
    try:
        original, main = images.save_photos(data, media_dir, f"p{p.id}-{uuid.uuid4().hex[:10]}")
    except Exception:
        raise AppError("Não consegui abrir essa foto. Use uma imagem JPG, PNG ou WebP.", 422)
    pos = int(session.scalar(sa.select(sa.func.coalesce(sa.func.max(ProductPhoto.position), -1)).where(ProductPhoto.product_id == p.id))) + 1
    session.add(ProductPhoto(product_id=p.id, merchant_id=merchant_id, position=pos, original_path=original, main_path=main, alt=p.name[:160]))
    session.flush()
    log(session, merchant_id, user_id, p.id, "photo_added")
    return get_admin(session, merchant_id, p.id)


def delete_photo(session: Session, merchant_id: int, photo_id: int, media_dir: Path, user_id: int | None = None) -> dict:
    ph = session.get(ProductPhoto, photo_id)
    if ph is None or ph.merchant_id != merchant_id:
        raise NotFoundError("Foto não encontrada.")
    pid = ph.product_id
    for name in (ph.original_path, ph.main_path):
        try:
            (media_dir / name).unlink(missing_ok=True)
        except OSError:
            pass
    session.delete(ph)
    session.flush()
    log(session, merchant_id, user_id, pid, "photo_deleted")
    return get_admin(session, merchant_id, pid)


def make_main_photo(session: Session, merchant_id: int, photo_id: int, user_id: int | None = None) -> dict:
    ph = session.get(ProductPhoto, photo_id)
    if ph is None or ph.merchant_id != merchant_id:
        raise NotFoundError("Foto não encontrada.")
    others = list(session.scalars(sa.select(ProductPhoto).where(ProductPhoto.product_id == ph.product_id, ProductPhoto.id != ph.id).order_by(ProductPhoto.position, ProductPhoto.id)))
    ph.position = 0
    for i, o in enumerate(others, start=1):
        o.position = i
    session.flush()
    log(session, merchant_id, user_id, ph.product_id, "photo_main")
    return get_admin(session, merchant_id, ph.product_id)


# ------------------------------------------------------------------ vitrine pública
def _badge(total_available: int, created_at) -> str:
    if total_available <= 0:
        return "Esgotado"
    if total_available <= LOW_PIECES:
        return "Últimas peças"
    if utcnow() - created_at <= timedelta(days=NEW_DAYS):
        return "Novo"
    return ""


def public_product_dict(p: Product, *, variants: list[Variant], photos: list[ProductPhoto], lv: dict, ptype: ProductType, full: bool) -> dict:
    vlist = []
    total = 0
    for x in _sorted_variants(variants):
        on_hand, reserved = inv.level_of(lv, x.id, "online")
        avail = max(0, on_hand - reserved)
        total += avail
        vlist.append({"id": x.id, "option1": x.option1, "option2": x.option2, "label": variant_label(x), "available": avail, "price_cents": effective_price(p, x), "compare_at_cents": list_price(p, x)})
    d = {
        "id": p.id, "code": p.code, "name": p.name, "category": p.category, "brand": p.brand, "price_cents": p.price_cents,
        "compare_at_cents": list_price(p), "discount_pct": discount_pct(p.price_cents, list_price(p)),
        "photo": media_url(photos[0].main_path) if photos else "", "badge": _badge(total, p.created_at), "available": total,
        "option_names": [ptype.label1, ptype.label2], "sizes": [x["option1"] for x in vlist if x["available"] > 0],
    }
    if full:
        d.update(description=p.description, photos=[media_url(ph.main_path) for ph in photos], variants=vlist)
    return d


def public_list(session: Session, *, q: str = "", category: str | list[str] = "", size: str | list[str] = "", sort: str = "novos", limit: int | None = None, page: int = 1) -> dict:
    """A vitrine é da Cidade Loja. Nada aqui diz de qual loja parceira a peça veio."""
    qq = (
        sa.select(Product, Merchant.is_platform_owner).join(Merchant, Merchant.id == Product.merchant_id)
        .where(Product.active.is_(True), Product.published_online.is_(True), Merchant.status == "active")
    )
    rows = list(session.execute(qq.order_by(Product.id.desc())))
    ids = [p.id for p, _ in rows]
    vs, phs = _variants(session, ids, only_active=True), _photos(session, ids)
    lv = inv.levels(session, None, [x.id for g in vs.values() for x in g])
    types = {t.id: t for t in session.scalars(sa.select(ProductType))}
    items = [public_product_dict(p, variants=vs.get(p.id, []), photos=phs.get(p.id, []), lv=lv, ptype=types[p.type_id], full=False) for p, _ in rows]
    # peça de loja parceira sem estoque no canal online não aparece (a Cidade Loja só mostra "esgotado" para o que é dela)
    own = {p.id: is_own for p, is_own in rows}
    items = [i for i in items if own[i["id"]] or i["available"] > 0]
    categories = sorted({i["category"] for i in items if i["category"]}, key=str.lower)
    sizes = sorted({s for i in items for s in i["sizes"]}, key=v.size_key)
    # contagens, vitrine e nome da opção sobre o catálogo inteiro (antes dos filtros e das páginas)
    counts = {"categories": {c: sum(1 for i in items if i["category"] == c) for c in categories}, "sizes": {s: sum(1 for i in items if s in i["sizes"]) for s in sizes}}
    featured = next(({"name": i["name"], "photo": i["photo"]} for i in items if i["photo"] and i["available"] > 0), None)
    size_label = next((i["option_names"][0] for i in items if i["option_names"][0]), "")
    catalog_total = len(items)
    if q:
        needle = q.strip().lower()
        items = [i for i in items if needle in i["name"].lower() or needle in i["category"].lower() or needle in i["brand"].lower()]
    cats = [c.lower() for c in ([category] if isinstance(category, str) else category) if c]
    sizes_wanted = [x for x in ([size] if isinstance(size, str) else size) if x]
    if cats:
        items = [i for i in items if i["category"].lower() in cats]
    if sizes_wanted:
        items = [i for i in items if any(x in i["sizes"] for x in sizes_wanted)]
    key = {"menor": lambda i: (i["available"] <= 0, i["price_cents"]), "maior": lambda i: (i["available"] <= 0, -i["price_cents"])}.get(sort)
    if key:
        items.sort(key=key)
    else:
        items.sort(key=lambda i: i["available"] <= 0)  # estável: novos primeiro, esgotados no fim
    total = len(items)
    if limit:
        limit = max(1, min(int(limit), 200))
        pages = max(1, -(-total // limit))
        page = max(1, min(int(page), pages))
        items = items[(page - 1) * limit: page * limit]
    else:
        limit, page, pages = total or 1, 1, 1
    return {"items": items, "total": total, "page": page, "pages": pages, "limit": limit, "catalog_total": catalog_total, "counts": counts, "featured": featured, "size_label": size_label,
            "facets": {"categories": categories, "sizes": sizes}}


def public_get(session: Session, product_id: int) -> dict:
    row = session.execute(
        sa.select(Product).join(Merchant, Merchant.id == Product.merchant_id)
        .where(Product.id == product_id, Product.active.is_(True), Product.published_online.is_(True), Merchant.status == "active")
    ).first()
    if row is None:
        raise NotFoundError("Produto não encontrado.")
    p = row[0]
    vs, phs = _variants(session, [p.id], only_active=True), _photos(session, [p.id])
    lv = inv.levels(session, None, [x.id for x in vs.get(p.id, [])])
    d = public_product_dict(p, variants=vs.get(p.id, []), photos=phs.get(p.id, []), lv=lv, ptype=session.get(ProductType, p.type_id), full=True)
    d["related"] = related_products(public_list(session)["items"], d, limit=RELATED_LIMIT)
    return d


RELATED_LIMIT = 12


def related_products(items: list[dict], base: dict, *, limit: int = RELATED_LIMIT) -> list[dict]:
    """Os mais parecidos primeiro (mesma categoria, depois mesma marca, depois preço próximo);
    em seguida o resto da vitrine, para o carrossel ter continuidade. Só o que está disponível."""
    cat, brand, price = (base.get("category") or "").lower(), (base.get("brand") or "").lower(), base.get("price_cents") or 0

    def rank(i: dict) -> tuple:
        same_cat = bool(cat) and (i["category"] or "").lower() == cat
        same_brand = bool(brand) and (i["brand"] or "").lower() == brand
        return (not same_cat, not same_brand, abs(i["price_cents"] - price), -i["id"])

    pool = [i for i in items if i["id"] != base["id"] and i["available"] > 0]
    return sorted(pool, key=rank)[:limit]
