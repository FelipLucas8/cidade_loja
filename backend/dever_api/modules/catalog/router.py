from __future__ import annotations

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile

from ...core.deps import Ctx, admin_ctx, get_session
from ...core.errors import AppError
from ..merchants import service as merchants
from . import service
from .schemas import ProductIn, ProductPatch, TypeIn, VariantIn, VariantPatch

admin = APIRouter(prefix="/admin", tags=["catálogo"])
public = APIRouter(prefix="/public", tags=["vitrine"])

MAX_PHOTO = 12 * 1024 * 1024


@admin.get("/product-types")
def types(ctx: Ctx = Depends(admin_ctx)):
    return {"items": service.list_types(ctx.session, ctx.merchant_id)}


@admin.post("/product-types")
def new_type(body: TypeIn, ctx: Ctx = Depends(admin_ctx)):
    return service.create_type(ctx.session, ctx.merchant_id, body.name, body.label1, body.label2)


@admin.get("/products")
def products(q: str = "", status: str = "", low: bool = False, limit: int = 200, offset: int = 0, ctx: Ctx = Depends(admin_ctx)):
    return service.list_admin(ctx.session, ctx.merchant_id, q=q, status=status, low=low, limit=min(limit, 500), offset=offset)


@admin.post("/products")
def new_product(body: ProductIn, ctx: Ctx = Depends(admin_ctx)):
    return service.create_product(ctx.session, ctx.merchant_id, ctx.user_id, body.model_dump())


@admin.get("/products/{product_id}")
def product(product_id: int, ctx: Ctx = Depends(admin_ctx)):
    return service.get_admin(ctx.session, ctx.merchant_id, product_id)


@admin.get("/products/{product_id}/caption")
def caption(product_id: int, ctx: Ctx = Depends(admin_ctx)):
    return service.caption(ctx.session, ctx.merchant_id, product_id)


@admin.patch("/products/{product_id}")
def patch_product(product_id: int, body: ProductPatch, ctx: Ctx = Depends(admin_ctx)):
    return service.update_product(ctx.session, ctx.merchant_id, product_id, body.model_dump(exclude_unset=True), ctx.user_id)


@admin.post("/products/{product_id}/variants")
def new_variant(product_id: int, body: VariantIn, ctx: Ctx = Depends(admin_ctx)):
    return service.add_variant(ctx.session, ctx.merchant_id, ctx.user_id, product_id, body.model_dump())


@admin.patch("/variants/{variant_id}")
def patch_variant(variant_id: int, body: VariantPatch, ctx: Ctx = Depends(admin_ctx)):
    return service.update_variant(ctx.session, ctx.merchant_id, variant_id, body.model_dump(exclude_unset=True), ctx.user_id)


@admin.post("/products/{product_id}/photos")
async def new_photo(product_id: int, request: Request, file: UploadFile = File(...), ctx: Ctx = Depends(admin_ctx)):
    data = await file.read(MAX_PHOTO + 1)
    if len(data) > MAX_PHOTO:
        raise AppError("A foto é grande demais (máximo 12 MB).", 413)
    return service.add_photo(ctx.session, ctx.merchant_id, product_id, data, request.app.state.settings.media_dir, ctx.user_id)


@admin.delete("/photos/{photo_id}")
def del_photo(photo_id: int, request: Request, ctx: Ctx = Depends(admin_ctx)):
    return service.delete_photo(ctx.session, ctx.merchant_id, photo_id, request.app.state.settings.media_dir, ctx.user_id)


@admin.post("/photos/{photo_id}/main")
def main_photo(photo_id: int, ctx: Ctx = Depends(admin_ctx)):
    return service.make_main_photo(ctx.session, ctx.merchant_id, photo_id, ctx.user_id)


# ---------------------------------------------------------------- público
@public.get("/store")
def store(session=Depends(get_session)):
    m = merchants.default_merchant(session)
    return merchants.profile_dict(session, m.id, admin=False)


@public.get("/products")
def public_products(q: str = "", category: list[str] = Query(default=[]), size: list[str] = Query(default=[]), sort: str = "novos", limit: int = 24, page: int = 1, session=Depends(get_session)):
    return service.public_list(session, q=q, category=category, size=size, sort=sort, limit=limit, page=page)


@public.get("/products/{product_id}")
def public_product(product_id: int, session=Depends(get_session)):
    return service.public_get(session, product_id)
