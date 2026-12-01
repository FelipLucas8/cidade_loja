"""Topo da loja (vitrine): modo texto, banner fixo ou carrossel automático, com as imagens de cada slide."""
from __future__ import annotations

import re
import uuid
from pathlib import Path

import sqlalchemy as sa
from PIL import ImageOps
from sqlalchemy.orm import Session

from ...core import validators as v
from ...core.errors import AppError, NotFoundError
from ...lib import images
from .models import HeroSlide, MerchantProfile

MODES = ("text", "banner", "carousel")
MAX_SLIDES = 8
WIDE = (1920, 720)  # 8:3
TALL = (1080, 1350)  # 4:5
MIN_WIDE_PX = 1400


def _url(name: str) -> str:
    return f"/media/{name}" if name else ""


def _clean_link(raw: str) -> str:
    link = (raw or "").strip()[:200]
    if not link or link.startswith("#") and re.fullmatch(r"#[\w-]{1,40}", link):
        return link
    if re.fullmatch(r"/[\w\-./?=&%#]*", link) and not link.startswith("//"):
        return link
    if re.fullmatch(r"https?://[^\s/]+\.[^\s/]+(/\S*)?", link, re.I):
        return link
    raise AppError('O link do botão deve ser um caminho da loja (como /p/3), "#produtos" ou um site começando com https://.', 422)


def _save(data: bytes, media_dir: Path, size: tuple[int, int], key: str) -> tuple[str, str]:
    """Enquadra no tamanho do banner e guarda. Devolve o nome do arquivo e um aviso (vazio se está tudo certo)."""
    try:
        img = images.load(data)
    except images.BadImage as exc:
        raise AppError(str(exc), 422)
    note = ""
    if size == WIDE and img.width < MIN_WIDE_PX:
        note = f"A imagem tem só {img.width} px de largura e pode ficar borrada em telas grandes. O ideal é {WIDE[0]} × {WIDE[1]} px."
    out = ImageOps.fit(img, size, method=images.Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    media_dir.mkdir(parents=True, exist_ok=True)
    name = f"{key}.jpg"
    out.save(media_dir / name, "JPEG", quality=88, optimize=True)
    return name, note


def _remove_file(media_dir: Path, name: str) -> None:
    if name and re.fullmatch(r"hero-[\w-]+\.jpg", name):
        (media_dir / name).unlink(missing_ok=True)


def _slides(session: Session, merchant_id: int) -> list[HeroSlide]:
    return list(session.scalars(sa.select(HeroSlide).where(HeroSlide.merchant_id == merchant_id).order_by(HeroSlide.position, HeroSlide.id)))


def _own(session: Session, merchant_id: int, slide_id: int) -> HeroSlide:
    s = session.get(HeroSlide, slide_id)
    if s is None or s.merchant_id != merchant_id:
        raise NotFoundError("Imagem do topo não encontrada.")
    return s


def slide_dict(s: HeroSlide) -> dict:
    return {"id": s.id, "image": _url(s.image_path), "mobile": _url(s.mobile_path), "title": s.title, "subtitle": s.subtitle, "button_label": s.button_label, "link": s.link, "active": s.active}


def admin_dict(session: Session, merchant_id: int) -> dict:
    p = session.get(MerchantProfile, merchant_id)
    return {"mode": p.hero_mode, "interval": p.hero_interval, "max_slides": MAX_SLIDES, "wide": list(WIDE), "tall": list(TALL), "slides": [slide_dict(s) for s in _slides(session, merchant_id)]}


def public_dict(session: Session, merchant_id: int) -> dict:
    """O que a loja precisa para desenhar o topo. Se escolheu banner ou carrossel mas não há imagem ativa, volta ao modo texto."""
    p = session.get(MerchantProfile, merchant_id)
    live = [slide_dict(s) for s in _slides(session, merchant_id) if s.active and s.image_path]
    mode = p.hero_mode if p.hero_mode in MODES else "text"
    if mode == "banner":
        live = live[:1]
    if mode != "text" and not live:
        mode = "text"
    if mode == "carousel" and len(live) == 1:
        mode = "banner"
    return {"mode": mode, "interval": max(3, min(p.hero_interval, 20)), "slides": [] if mode == "text" else [{k: s[k] for k in ("id", "image", "mobile", "title", "subtitle", "button_label", "link")} for s in live]}


def set_mode(session: Session, merchant_id: int, mode: str | None, interval: int | None) -> None:
    p = session.get(MerchantProfile, merchant_id)
    if mode is not None:
        if mode not in MODES:
            raise AppError("Escolha texto, banner fixo ou carrossel.", 422)
        p.hero_mode = mode
    if interval is not None:
        p.hero_interval = max(3, min(int(interval), 20))


def add_slide(session: Session, merchant_id: int, data: bytes, media_dir: Path) -> dict:
    existing = _slides(session, merchant_id)
    if len(existing) >= MAX_SLIDES:
        raise AppError(f"Cada loja pode ter até {MAX_SLIDES} imagens no topo. Apague uma para subir outra.", 422)
    name, note = _save(data, media_dir, WIDE, f"hero-{merchant_id}-{uuid.uuid4().hex[:10]}")
    s = HeroSlide(merchant_id=merchant_id, position=(existing[-1].position + 1) if existing else 0, image_path=name)
    session.add(s)
    session.flush()
    out = admin_dict(session, merchant_id)
    out["note"] = note
    return out


def update_slide(session: Session, merchant_id: int, slide_id: int, data: dict) -> dict:
    s = _own(session, merchant_id, slide_id)
    for k, limit in (("title", 60), ("subtitle", 160), ("button_label", 30)):
        if data.get(k) is not None:
            setattr(s, k, v.clean_text(data[k], limit))
    if data.get("link") is not None:
        s.link = _clean_link(data["link"])
    if data.get("active") is not None:
        s.active = bool(data["active"])
    session.flush()
    return admin_dict(session, merchant_id)


def set_image(session: Session, merchant_id: int, slide_id: int, kind: str, data: bytes, media_dir: Path) -> dict:
    s = _own(session, merchant_id, slide_id)
    if kind not in ("wide", "tall"):
        raise AppError("Tipo de imagem inválido.", 422)
    name, note = _save(data, media_dir, WIDE if kind == "wide" else TALL, f"hero-{merchant_id}-{uuid.uuid4().hex[:10]}")
    if kind == "wide":
        _remove_file(media_dir, s.image_path)
        s.image_path = name
    else:
        _remove_file(media_dir, s.mobile_path)
        s.mobile_path = name
    session.flush()
    out = admin_dict(session, merchant_id)
    out["note"] = note
    return out


def remove_mobile(session: Session, merchant_id: int, slide_id: int, media_dir: Path) -> dict:
    s = _own(session, merchant_id, slide_id)
    _remove_file(media_dir, s.mobile_path)
    s.mobile_path = ""
    session.flush()
    return admin_dict(session, merchant_id)


def delete_slide(session: Session, merchant_id: int, slide_id: int, media_dir: Path) -> dict:
    s = _own(session, merchant_id, slide_id)
    _remove_file(media_dir, s.image_path)
    _remove_file(media_dir, s.mobile_path)
    session.delete(s)
    session.flush()
    return admin_dict(session, merchant_id)


def reorder(session: Session, merchant_id: int, ids: list[int]) -> dict:
    slides = {s.id: s for s in _slides(session, merchant_id)}
    if set(ids) != set(slides) or len(ids) != len(set(ids)):
        raise AppError("A ordem enviada não bate com as imagens da loja. Recarregue a página.", 409)
    for pos, sid in enumerate(ids):
        slides[sid].position = pos
    session.flush()
    return admin_dict(session, merchant_id)
