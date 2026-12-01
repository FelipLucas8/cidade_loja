from __future__ import annotations

from fastapi import APIRouter, Depends

from ...core.deps import Ctx, admin_ctx
from . import ops
from .schemas import AdjustIn, AllocationIn, CounterSaleIn, ReallocateIn, ReceiveIn

router = APIRouter(prefix="/admin", tags=["estoque"])


@router.post("/stock/receive")
def receive(body: ReceiveIn, ctx: Ctx = Depends(admin_ctx)):
    return ops.receive(ctx.session, ctx.merchant_id, ctx.user_id, body.variant_id, body.qty, body.unit_cost_cents, body.note)


@router.post("/stock/adjust")
def adjust(body: AdjustIn, ctx: Ctx = Depends(admin_ctx)):
    return ops.adjust(ctx.session, ctx.merchant_id, ctx.user_id, body.model_dump())


@router.post("/stock/reallocate")
def reallocate(body: ReallocateIn, ctx: Ctx = Depends(admin_ctx)):
    return ops.reallocate(ctx.session, ctx.merchant_id, ctx.user_id, body.model_dump())


@router.get("/stock/movements")
def movements(variant_id: int | None = None, product_id: int | None = None, limit: int = 100, ctx: Ctx = Depends(admin_ctx)):
    return {"items": ops.movements(ctx.session, ctx.merchant_id, variant_id, limit, product_id)}


@router.get("/stock/sellable")
def sellable(ctx: Ctx = Depends(admin_ctx)):
    return {"items": ops.sellable(ctx.session, ctx.merchant_id)}


@router.get("/stock/reconcile")
def reconcile(ctx: Ctx = Depends(admin_ctx)):
    return ops.reconcile(ctx.session, ctx.merchant_id)


@router.get("/stock/allocation")
def allocation(ctx: Ctx = Depends(admin_ctx)):
    return ops.allocation(ctx.session, ctx.merchant_id)


@router.put("/stock/allocation/{channel}")
def set_default(channel: str, body: AllocationIn, ctx: Ctx = Depends(admin_ctx)):
    return ops.set_default_rule(ctx.session, ctx.merchant_id, ctx.user_id, channel, body.model_dump())


@router.put("/stock/allocation/{channel}/variants/{variant_id}")
def set_override(channel: str, variant_id: int, body: AllocationIn, ctx: Ctx = Depends(admin_ctx)):
    return ops.set_override(ctx.session, ctx.merchant_id, ctx.user_id, channel, variant_id, body.model_dump())


@router.delete("/stock/allocation/{channel}/variants/{variant_id}")
def clear_override(channel: str, variant_id: int, ctx: Ctx = Depends(admin_ctx)):
    return ops.clear_override(ctx.session, ctx.merchant_id, channel, variant_id)


@router.post("/sales/counter")
def counter_sale(body: CounterSaleIn, ctx: Ctx = Depends(admin_ctx)):
    return ops.counter_sale(ctx.session, ctx.merchant_id, ctx.user_id, [x.model_dump() for x in body.lines], body.note)


@router.post("/sales/counter/{movement_id}/refund")
def refund(movement_id: int, ctx: Ctx = Depends(admin_ctx)):
    return ops.refund_counter(ctx.session, ctx.merchant_id, ctx.user_id, movement_id)
