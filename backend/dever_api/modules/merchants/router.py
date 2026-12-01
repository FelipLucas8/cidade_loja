from __future__ import annotations

import time
from collections import defaultdict

import sqlalchemy as sa
from fastapi import APIRouter, Depends, File, Request, Response, UploadFile
from sqlalchemy.orm import Session

from ...core.deps import COOKIE, Ctx, admin_ctx, get_session
from ...core.errors import AppError, UnauthorizedError
from ...core.security import hash_password, verify_password
from . import hero, service
from .models import Merchant, User
from .schemas import LoginIn, PasswordIn, ProfileIn, SlideIn, SlideOrderIn

router = APIRouter(tags=["auth e loja"])
MAX_IMAGE = 12 * 1024 * 1024
_attempts: dict[str, list[float]] = defaultdict(list)  # só guarda erros de senha; zera quando acerta


def _check_throttle(key: str, limit: int = 8, window: int = 600) -> None:
    now = time.time()
    _attempts[key] = [t for t in _attempts[key] if now - t < window]
    if len(_attempts[key]) >= limit:
        raise AppError("Muitas tentativas. Espere alguns minutos e tente de novo.", 429)


def _fail(key: str) -> None:
    _attempts[key].append(time.time())


@router.post("/auth/login")
def login(body: LoginIn, request: Request, response: Response, session: Session = Depends(get_session)):
    email = body.email.strip().lower()
    key = f"{request.client.host if request.client else '?'}:{email}"
    _check_throttle(key)
    user = session.scalar(sa.select(User).where(User.email == email))
    if not user or not user.active or not verify_password(body.password, user.password_hash):
        _fail(key)
        session.commit()
        raise UnauthorizedError("E-mail ou senha incorretos.")
    _attempts.pop(key, None)
    from ...core.db import utcnow

    user.last_login_at = utcnow()
    s = request.app.state
    response.set_cookie(COOKIE, s.signer.make(user.id), max_age=s.signer.max_age, httponly=True, samesite="lax", secure=s.settings.cookie_secure, path="/")
    return {"ok": True, "name": user.name}


@router.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/auth/me")
def me(ctx: Ctx = Depends(admin_ctx)):
    u = ctx.session.get(User, ctx.user_id)
    m = ctx.session.get(Merchant, ctx.merchant_id)
    return {"name": u.name, "email": u.email, "role": ctx.role, "platform": ctx.platform, "merchant": {"id": m.id, "slug": m.slug, "name": m.trade_name, "plan": m.plan}}


@router.put("/auth/password")
def change_password(body: PasswordIn, ctx: Ctx = Depends(admin_ctx)):
    """Troca a própria senha. Pede a senha atual (e conta como tentativa errada se ela não bater)."""
    u = ctx.session.get(User, ctx.user_id)
    key = f"pw:{u.id}"
    _check_throttle(key)
    if not verify_password(body.current, u.password_hash):
        _fail(key)
        ctx.session.commit()
        raise AppError("A senha atual não confere.", 422)
    if len(body.new) < 8:
        raise AppError("A senha nova precisa ter pelo menos 8 caracteres.", 422)
    if body.new == body.current:
        raise AppError("A senha nova precisa ser diferente da atual.", 422)
    _attempts.pop(key, None)
    u.password_hash = hash_password(body.new)
    return {"ok": True}


@router.get("/admin/profile")
def get_profile(ctx: Ctx = Depends(admin_ctx)):
    return service.profile_dict(ctx.session, ctx.merchant_id, admin=True)


@router.put("/admin/profile")
def put_profile(body: ProfileIn, ctx: Ctx = Depends(admin_ctx)):
    return service.update_profile(ctx.session, ctx.merchant_id, body.model_dump(exclude_unset=True))


# ------------------------------------------------------------------ topo da loja (banner / carrossel)
async def _read(file: UploadFile) -> bytes:
    data = await file.read(MAX_IMAGE + 1)
    if len(data) > MAX_IMAGE:
        raise AppError("A imagem é grande demais (máximo 12 MB).", 413)
    return data


@router.get("/admin/hero")
def get_hero(ctx: Ctx = Depends(admin_ctx)):
    return hero.admin_dict(ctx.session, ctx.merchant_id)


@router.post("/admin/hero/slides")
async def add_slide(request: Request, file: UploadFile = File(...), ctx: Ctx = Depends(admin_ctx)):
    return hero.add_slide(ctx.session, ctx.merchant_id, await _read(file), request.app.state.settings.media_dir)


@router.post("/admin/hero/slides/order")
def order_slides(body: SlideOrderIn, ctx: Ctx = Depends(admin_ctx)):
    return hero.reorder(ctx.session, ctx.merchant_id, body.ids)


@router.patch("/admin/hero/slides/{slide_id}")
def patch_slide(slide_id: int, body: SlideIn, ctx: Ctx = Depends(admin_ctx)):
    return hero.update_slide(ctx.session, ctx.merchant_id, slide_id, body.model_dump(exclude_unset=True))


@router.post("/admin/hero/slides/{slide_id}/image")
async def replace_slide_image(slide_id: int, request: Request, kind: str = "wide", file: UploadFile = File(...), ctx: Ctx = Depends(admin_ctx)):
    return hero.set_image(ctx.session, ctx.merchant_id, slide_id, kind, await _read(file), request.app.state.settings.media_dir)


@router.delete("/admin/hero/slides/{slide_id}/mobile")
def delete_slide_mobile(slide_id: int, request: Request, ctx: Ctx = Depends(admin_ctx)):
    return hero.remove_mobile(ctx.session, ctx.merchant_id, slide_id, request.app.state.settings.media_dir)


@router.delete("/admin/hero/slides/{slide_id}")
def delete_slide(slide_id: int, request: Request, ctx: Ctx = Depends(admin_ctx)):
    return hero.delete_slide(ctx.session, ctx.merchant_id, slide_id, request.app.state.settings.media_dir)
