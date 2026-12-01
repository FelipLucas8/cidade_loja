from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Request

from ...core.deps import Ctx, admin_ctx, get_session, platform_ctx
from ...lib import cep as cep_lib
from ..messaging import service as messaging
from ..payments import service as payments
from . import service
from .schemas import CancelIn, CartCheckIn, CheckoutIn, DeliveryIn, InvoiceIn, ReturnIn

public = APIRouter(prefix="/public", tags=["compra"])
admin = APIRouter(prefix="/admin", tags=["pedidos"])


@public.get("/cep/{cep}")
def cep(cep: str, request: Request):
    d = cep_lib.digits(cep)
    if len(d) != 8:
        return {"state": "invalid"}
    lookup = request.app.state.cep_lookup
    r = lookup(d)
    if r is False:
        return {"state": "notfound"}
    if r is None:
        return {"state": "unavailable"}
    return {"state": "ok", **r}


@public.post("/cart/check")
def cart_check(body: CartCheckIn, session=Depends(get_session)):
    return service.check_cart(session, [x.model_dump() for x in body.lines])


@public.post("/checkout")
def checkout(body: CheckoutIn, request: Request, tasks: BackgroundTasks, session=Depends(get_session)):
    gateway = payments.pix_gateway(request.app.state.settings, request.app.state.asaas_http)
    res = service.create_checkout(session, [x.model_dump() for x in body.lines], body.customer.model_dump(), cep_lookup=request.app.state.cep_lookup, pix_gateway=gateway)
    session.commit()  # grava antes de tentar enviar o WhatsApp (se o envio falhar, a tarefa agendada tenta de novo)
    tasks.add_task(messaging.send_pending_now, request.app.state.engine, request.app.state.settings)
    return res


@public.get("/orders/{token}")
def tracking(token: str, session=Depends(get_session)):
    return service.tracking(session, token)


@public.get("/orders/{token}/state")
def state(token: str, session=Depends(get_session)):
    return service.tracking_state(session, token)


@public.post("/orders/{token}/paid")
def paid(token: str, session=Depends(get_session)):
    return service.report_paid(session, token)


@public.post("/orders/{token}/return")
def return_request(token: str, body: ReturnIn, session=Depends(get_session)):
    return service.request_return(session, token, body.order_no, body.reason)


@admin.get("/orders")
def orders(status: str = "abertos", limit: int = 50, offset: int = 0, ctx: Ctx = Depends(platform_ctx)):
    return service.list_orders(ctx.session, ctx.merchant_id, status, limit, offset)


@admin.get("/orders/{order_id}")
def order(order_id: int, ctx: Ctx = Depends(platform_ctx)):
    return service.get_order(ctx.session, ctx.merchant_id, order_id)


@admin.post("/orders/{order_id}/confirm-payment")
def confirm(order_id: int, ctx: Ctx = Depends(platform_ctx)):
    return service.confirm_payment(ctx.session, ctx.merchant_id, ctx.user_id, order_id)


@admin.post("/orders/{order_id}/advance")
def advance(order_id: int, ctx: Ctx = Depends(platform_ctx)):
    return service.advance(ctx.session, ctx.merchant_id, order_id)


@admin.post("/orders/{order_id}/cancel")
def cancel(order_id: int, body: CancelIn, ctx: Ctx = Depends(platform_ctx)):
    return service.cancel(ctx.session, ctx.merchant_id, order_id, note=body.note)


@admin.post("/orders/{order_id}/reject-return")
def reject_return(order_id: int, body: CancelIn, ctx: Ctx = Depends(platform_ctx)):
    return service.reject_return(ctx.session, ctx.merchant_id, order_id, body.note)


@admin.put("/orders/{order_id}/delivery")
def delivery(order_id: int, body: DeliveryIn, ctx: Ctx = Depends(platform_ctx)):
    return service.set_delivery_info(ctx.session, ctx.merchant_id, order_id, body.courier, body.eta_date, body.eta_period, body.note)


@admin.get("/deliveries")
def deliveries(ctx: Ctx = Depends(platform_ctx)):
    return service.deliveries(ctx.session, ctx.merchant_id)


@admin.put("/orders/{order_id}/invoice")
def invoice(order_id: int, body: InvoiceIn, ctx: Ctx = Depends(admin_ctx)):
    """A loja que vendeu a peça (ou a Cidade Loja) informa o número e a chave da nota fiscal."""
    return service.set_invoice(ctx.session, ctx.merchant_id, order_id, body.number, body.key)


@admin.post("/orders/{order_id}/picked-up")
def picked_up(order_id: int, ctx: Ctx = Depends(platform_ctx)):
    return service.mark_picked_up(ctx.session, ctx.merchant_id, order_id)


@admin.get("/pickups")
def pickups(ctx: Ctx = Depends(platform_ctx)):
    return service.pickups(ctx.session, ctx.merchant_id)
