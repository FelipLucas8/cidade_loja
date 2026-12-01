"""Peças que as rotas pedem ao FastAPI: sessão do banco, usuário logado e a loja (merchant) em que ele está trabalhando."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

import sqlalchemy as sa
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from .errors import ForbiddenError, UnauthorizedError

COOKIE = "dever_session"


def get_session(request: Request) -> Iterator[Session]:
    """Uma transação por requisição: grava tudo se der certo, desfaz tudo se der erro."""
    with Session(request.app.state.engine) as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise


@dataclass
class Ctx:
    user_id: int
    merchant_id: int
    role: str
    session: Session
    platform: bool = False  # a loja em que ele trabalha é a da própria plataforma (Cidade Loja)


def admin_ctx(request: Request, session: Session = Depends(get_session)) -> Ctx:
    from ..modules.merchants.models import Membership, Merchant, User

    token = request.cookies.get(COOKIE)
    uid = request.app.state.signer.read(token) if token else None
    if uid is None:
        raise UnauthorizedError("Entre para continuar.")
    user = session.get(User, uid)
    if user is None or not user.active:
        raise UnauthorizedError("Entre para continuar.")
    q = sa.select(Membership).where(Membership.user_id == uid).order_by(Membership.merchant_id)
    wanted = request.headers.get("x-merchant-id")
    if wanted and wanted.isdigit():
        q = q.where(Membership.merchant_id == int(wanted))
    m = session.scalars(q).first()
    if m is None:
        raise ForbiddenError("Você não tem acesso a essa loja.")
    merchant = session.get(Merchant, m.merchant_id)
    if merchant is None or merchant.status != "active":
        raise ForbiddenError("Essa loja está pausada. Fale com a Cidade Loja.")
    return Ctx(user_id=uid, merchant_id=m.merchant_id, role=m.role, session=session, platform=bool(merchant.is_platform_owner))


def platform_ctx(ctx: Ctx = Depends(admin_ctx)) -> Ctx:
    """Telas que mostram dados de clientes ou mexem em outras lojas: só a loja da plataforma entra."""
    if not ctx.platform:
        raise ForbiddenError("Essa tela é só da loja da plataforma.")
    return ctx
