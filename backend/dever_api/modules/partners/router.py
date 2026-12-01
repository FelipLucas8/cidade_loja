from __future__ import annotations

from fastapi import APIRouter, Depends

from ...core.deps import Ctx, admin_ctx, platform_ctx
from ...core.errors import ForbiddenError
from . import service
from .schemas import PartnerIn, PartnerPatch, PayoutIn

router = APIRouter(prefix="/admin", tags=["lojas parceiras"])


@router.get("/partners")
def partners(ctx: Ctx = Depends(platform_ctx)):
    return service.overview(ctx.session)


@router.post("/partners")
def create(body: PartnerIn, ctx: Ctx = Depends(platform_ctx)):
    return service.create(ctx.session, ctx.user_id, body.model_dump())


@router.get("/partners/{merchant_id}")
def get(merchant_id: int, ctx: Ctx = Depends(platform_ctx)):
    return service.detail(ctx.session, merchant_id)


@router.patch("/partners/{merchant_id}")
def update(merchant_id: int, body: PartnerPatch, ctx: Ctx = Depends(platform_ctx)):
    return service.update(ctx.session, ctx.user_id, merchant_id, body.model_dump(exclude_unset=True))


@router.post("/partners/{merchant_id}/new-password")
def new_password(merchant_id: int, ctx: Ctx = Depends(platform_ctx)):
    return service.new_password(ctx.session, merchant_id)


@router.get("/partners/{merchant_id}/statement")
def partner_statement(merchant_id: int, ctx: Ctx = Depends(platform_ctx)):
    service._partner(ctx.session, merchant_id)
    return service.statement(ctx.session, merchant_id)


@router.post("/partners/{merchant_id}/payout")
def partner_payout(merchant_id: int, body: PayoutIn, ctx: Ctx = Depends(platform_ctx)):
    return service.payout(ctx.session, merchant_id, body.reference)


@router.get("/statement")
def my_statement(ctx: Ctx = Depends(admin_ctx)):
    """O extrato da loja parceira que está logada."""
    if ctx.platform:
        raise ForbiddenError("A Cidade Loja vê o extrato de cada parceira na tela Parceiros.")
    return service.statement(ctx.session, ctx.merchant_id)
