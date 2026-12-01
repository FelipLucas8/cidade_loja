"""Lojas: criação da primeira loja, perfil público e dados de quem vende."""
from __future__ import annotations

import re

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core import validators as v
from ...core.errors import AppError, NotFoundError
from ...core.security import hash_password
from ...lib import pix
from ..catalog.models import ProductType
from ..inventory.models import AllocationDefault
from . import hero
from .models import Channel, Location, Membership, Merchant, MerchantChannel, MerchantProfile, User

DEFAULT_TYPES = [
    ("Roupas", "ROU", "Tamanho", "Cor"),
    ("Calçados", "CAL", "Número", "Cor"),
    ("Acessórios", "ACE", "Modelo", "Cor"),
    ("Eletrônicos", "ELE", "Modelo", "Voltagem"),
    ("Beleza e cosméticos", "BEL", "Volume", "Fragrância"),
    ("Alimentos e bebidas", "ALI", "Embalagem", "Sabor"),
    ("Outros", "OUT", "Opção", "Variação"),
]


def slugify(text: str) -> str:
    import unicodedata

    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:50] or "loja"


def create_merchant(session: Session, *, store_name: str, platform_owner: bool = False, online_share: str = "none") -> Merchant:
    """Cria uma loja completa: perfil, lugar padrão, canais, regra de estoque e tipos de produto."""
    base = slugify(store_name)
    slug, n = base, 2
    while session.scalar(sa.select(Merchant.id).where(Merchant.slug == slug)):
        slug, n = f"{base}-{n}", n + 1
    m = Merchant(slug=slug, legal_name="", trade_name=store_name[:80], is_platform_owner=platform_owner)
    session.add(m)
    session.flush()
    session.add(MerchantProfile(merchant_id=m.id, store_name=store_name[:80]))
    session.add(Location(merchant_id=m.id, name="Loja", is_default=True))
    for ch in session.scalars(sa.select(Channel)):
        session.add(MerchantChannel(merchant_id=m.id, channel_id=ch.id, enabled=True))
        if ch.code == "online":
            session.add(AllocationDefault(merchant_id=m.id, channel_id=ch.id, mode=online_share))
    for name, code, l1, l2 in DEFAULT_TYPES:
        session.add(ProductType(merchant_id=m.id, name=name, code=code, label1=l1, label2=l2))
    session.flush()
    return m


def bootstrap(session: Session, *, email: str, password: str, name: str, store_name: str) -> Merchant:
    """Primeira instalação: a loja da própria plataforma (vende 100% do estoque online) e o dono dela."""
    from ...core.seed import seed_channels

    seed_channels(session)
    existing = session.scalar(sa.select(Merchant).where(Merchant.is_platform_owner.is_(True)))
    if existing:
        return existing
    if len(password) < 8:
        raise AppError("A senha precisa ter pelo menos 8 caracteres.", 422)
    m = create_merchant(session, store_name=store_name, platform_owner=True, online_share="all")
    user = User(email=email.strip().lower(), name=name.strip()[:80] or "Dono", password_hash=hash_password(password), is_platform_admin=True)
    session.add(user)
    session.flush()
    session.add(Membership(user_id=user.id, merchant_id=m.id, role="owner"))
    session.flush()
    return m


def default_merchant(session: Session) -> Merchant:
    m = session.scalar(sa.select(Merchant).where(Merchant.is_platform_owner.is_(True)).order_by(Merchant.id))
    if m is None:
        raise NotFoundError("A loja ainda não foi criada.")
    return m


def merchant_by_slug(session: Session, slug: str) -> Merchant:
    if slug == "default":
        return default_merchant(session)
    m = session.scalar(sa.select(Merchant).where(Merchant.slug == slug, Merchant.status == "active"))
    if m is None:
        raise NotFoundError("Loja não encontrada.")
    return m


# ------------------------------------------------------------------ perfil
PUBLIC_FIELDS = ("store_name", "city", "whatsapp", "instagram", "public_url", "accent", "banner_title", "banner_text", "policy", "hours", "delivery_eta", "about",
                 "delivery_fee_cents", "pickup_enabled", "pickup_address", "delivery_city_only", "reserve_hours", "notice_enabled", "notice_text")


def profile_dict(session: Session, merchant_id: int, *, admin: bool) -> dict:
    m = session.get(Merchant, merchant_id)
    p = session.get(MerchantProfile, merchant_id)
    out = {f: getattr(p, f) for f in PUBLIC_FIELDS}
    out["slug"] = m.slug
    out["seller"] = {"name": m.legal_name, "doc": m.doc, "doc_formatted": v.fmt_doc(m.doc), "doc_kind": m.doc_type if m.doc else "", "address": p.address, "email": p.email}
    out["hero"] = hero.public_dict(session, merchant_id)
    if admin:
        out.update(hero_mode=p.hero_mode, hero_interval=p.hero_interval)
        out.update(pix_key=p.pix_key, pix_key_type=p.pix_key_type, pix_name=p.pix_name, low_stock_default=p.low_stock_default)
    return out


def update_profile(session: Session, merchant_id: int, data: dict) -> dict:
    """Valida e grava o perfil. `data` pode ter só alguns campos; o resto fica como está."""
    m = session.get(Merchant, merchant_id)
    p = session.get(MerchantProfile, merchant_id)
    d = dict(data)
    notes: list[str] = []

    def has(k):
        return k in d and d[k] is not None

    if has("accent") and not re.fullmatch(r"#[0-9a-fA-F]{6}", d["accent"]):
        d["accent"] = "#111111"
    if has("whatsapp"):
        wa = v.digits(d["whatsapp"])
        if wa.startswith("55") and len(wa) > 11:
            wa = wa[2:]
        if wa and not v.valid_phone(wa):
            raise AppError("WhatsApp inválido. Digite o DDD e o número, por exemplo (15) 99999-1234.", 422)
        d["whatsapp"] = ("55" + wa) if wa else ""
    if has("pix_key") or has("pix_key_type"):
        raw = d.get("pix_key", p.pix_key) or ""
        kind = d.get("pix_key_type", p.pix_key_type)
        kind = kind if kind in pix.KINDS else None
        try:
            key = pix.normalize_key(raw, kind)
            kind = kind or (pix.guess_kind(key) if key else "")
        except ValueError as exc:
            raise AppError(str(exc), 422)
        d["pix_key"], d["pix_key_type"] = key, kind
        if key and re.sub(r"\W", "", key).lower() != re.sub(r"\W", "", raw).lower():
            notes.append(f"Chave Pix guardada como {pix.display_key(key, kind)}. Confira se está certa.")
    if has("public_url"):
        url = v.clean_url(d["public_url"])
        if url and not re.fullmatch(r"https?://[^\s/]+\.[^\s/]+(/\S*)?|https?://localhost(:\d+)?(/\S*)?", url):
            raise AppError('O endereço público precisa ser um site, por exemplo minhaloja.com.br. O endereço da loja física vai em "Endereço para retirada".', 422)
        d["public_url"] = url
    if has("seller_doc"):
        doc = v.digits(d["seller_doc"])
        kind = v.doc_kind(doc) if doc else ""
        if doc and not kind:
            raise AppError("CPF ou CNPJ do vendedor inválido. Confira os números.", 422)
        m.doc, m.doc_type = doc, (kind or "CPF")
    if has("seller_name"):
        m.legal_name = v.clean_person(d["seller_name"])
    if has("seller_email"):
        mail = d["seller_email"].strip().lower()
        if mail and not v.valid_email(mail):
            raise AppError("E-mail de atendimento inválido. Exemplo: contato@minhaloja.com.br", 422)
        p.email = mail[:80]
    if has("seller_address"):
        p.address = v.clean_text(d["seller_address"], 200)
    simple_text = {"store_name": 80, "city": 60, "hours": 80, "delivery_eta": 140, "banner_title": 60, "banner_text": 160, "pickup_address": 200, "notice_text": 160}
    for k, limit in simple_text.items():
        if has(k):
            setattr(p, k, v.clean_text(d[k], limit) if k != "city" else re.sub(r"[^A-Za-zÀ-ÿ' .-]", "", d[k]).strip()[:60])
    if has("store_name"):
        p.store_name = p.store_name or "Minha loja"
        m.trade_name = p.store_name
    if has("instagram"):
        p.instagram = v.clean_handle(d["instagram"])
    if has("about"):
        p.about = d["about"].strip()[:1200]
    if has("policy"):
        p.policy = d["policy"].strip()[:600]
    if has("pix_name"):
        p.pix_name = pix.clean(d["pix_name"], 25).title() if d["pix_name"].strip() else ""
    for k in ("accent", "pix_key", "pix_key_type", "public_url", "whatsapp"):
        if has(k):
            setattr(p, k, d[k])
    if has("delivery_fee_cents"):
        p.delivery_fee_cents = max(0, min(int(d["delivery_fee_cents"]), 100_000_00))
    if has("reserve_hours"):
        p.reserve_hours = max(0, min(int(d["reserve_hours"]), 720))
    if has("low_stock_default"):
        p.low_stock_default = max(0, min(int(d["low_stock_default"]), 1000))
    for k in ("pickup_enabled", "delivery_city_only", "notice_enabled"):
        if has(k):
            setattr(p, k, bool(d[k]))
    if has("hero_mode") or has("hero_interval"):
        hero.set_mode(session, merchant_id, d.get("hero_mode"), d.get("hero_interval"))
    session.flush()
    out = profile_dict(session, merchant_id, admin=True)
    out["notes"] = notes
    return out
