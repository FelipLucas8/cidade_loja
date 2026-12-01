from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from ...core.deps import Ctx, get_session, platform_ctx
from ..merchants import service as merchants
from . import service

admin = APIRouter(prefix="/admin", tags=["whatsapp"])
public = APIRouter(prefix="/public", tags=["whatsapp"])


class ConsentIn(BaseModel):
    opt_in: bool


class StatusIn(BaseModel):
    status: str = Field(max_length=10)


class ContactIn(BaseModel):
    name: str = Field(max_length=120)
    phone: str = Field(max_length=30)
    confirmed: bool = False


class CampaignIn(BaseModel):
    title: str = Field(max_length=120)
    body: str = Field(max_length=2000)
    segment: str = Field(default="todos", max_length=8)


class FaqIn(BaseModel):
    question: str = Field(default="", max_length=200)
    answer: str = Field(default="", max_length=2000)
    active: bool = True


class FaqListIn(BaseModel):
    items: list[FaqIn] = Field(max_length=60)


# ------------------------------------------------------------------ público
@public.post("/orders/{token}/marketing")
def consent(token: str, body: ConsentIn, session=Depends(get_session)):
    return service.set_checkout_consent(session, token, body.opt_in)


@public.get("/faq")
def faq(session=Depends(get_session)):
    return service.public_faq(session, merchants.default_merchant(session).id)


# ------------------------------------------------------------------ painel
@admin.get("/whatsapp")
def overview(request: Request, ctx: Ctx = Depends(platform_ctx)):
    return service.overview(ctx.session, ctx.merchant_id, request.app.state.settings)


@admin.get("/whatsapp/messages")
def messages(kind: str = "", status: str = "", campaign_id: int | None = None, limit: int = 100, offset: int = 0, ctx: Ctx = Depends(platform_ctx)):
    return service.list_messages(ctx.session, ctx.merchant_id, kind=kind, status=status, campaign_id=campaign_id, limit=limit, offset=offset)


@admin.post("/whatsapp/messages/{mid}/status")
def message_status(mid: int, body: StatusIn, ctx: Ctx = Depends(platform_ctx)):
    return service.mark_message(ctx.session, ctx.merchant_id, mid, body.status)


@admin.post("/whatsapp/send-now")
def send_now(request: Request, ctx: Ctx = Depends(platform_ctx)):
    """Tenta enviar agora as mensagens de compra pendentes (modo automático)."""
    return service.send_pending(ctx.session, request.app.state.settings)


@admin.get("/whatsapp/contacts")
def contacts(q: str = "", only_in: bool = False, ctx: Ctx = Depends(platform_ctx)):
    return service.list_contacts(ctx.session, ctx.merchant_id, q=q, only_in=only_in)


@admin.post("/whatsapp/contacts")
def contact_add(body: ContactIn, ctx: Ctx = Depends(platform_ctx)):
    from ...core.errors import AppError

    if not body.confirmed:
        raise AppError("Marque que o cliente aceitou receber promoções.", 422)
    return service.add_contact(ctx.session, ctx.merchant_id, body.name, body.phone)


@admin.post("/whatsapp/contacts/{cid}/optout")
def contact_optout(cid: int, ctx: Ctx = Depends(platform_ctx)):
    return service.optout_contact(ctx.session, ctx.merchant_id, cid)


@admin.get("/whatsapp/campaigns")
def campaigns(ctx: Ctx = Depends(platform_ctx)):
    return service.list_campaigns(ctx.session, ctx.merchant_id)


@admin.post("/whatsapp/campaigns")
def campaign_new(body: CampaignIn, ctx: Ctx = Depends(platform_ctx)):
    return service.create_campaign(ctx.session, ctx.merchant_id, body.title, body.body, body.segment)


@admin.delete("/whatsapp/campaigns/{cid}")
def campaign_delete(cid: int, ctx: Ctx = Depends(platform_ctx)):
    return service.delete_campaign(ctx.session, ctx.merchant_id, cid)


@admin.get("/faq")
def faq_admin(ctx: Ctx = Depends(platform_ctx)):
    items, suggested = service.faq_items(ctx.session, ctx.merchant_id, only_active=False)
    return {"items": items, "suggested": suggested}


@admin.put("/faq")
def faq_save(body: FaqListIn, ctx: Ctx = Depends(platform_ctx)):
    return service.save_faq(ctx.session, ctx.merchant_id, [i.model_dump() for i in body.items])
