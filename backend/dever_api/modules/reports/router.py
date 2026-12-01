from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Request, Response

from ...core.deps import Ctx, admin_ctx, platform_ctx
from ...core.timez import local_today
from . import activity, customers, service

router = APIRouter(prefix="/admin", tags=["relatórios"])


@router.get("/dashboard")
def dashboard(days: int = 30, ctx: Ctx = Depends(admin_ctx)):
    return service.dashboard(ctx.session, ctx.merchant_id, days)


@router.get("/checklist")
def checklist(ctx: Ctx = Depends(admin_ctx)):
    return service.checklist(ctx.session, ctx.merchant_id)


@router.get("/sales")
def sales(days: int = 30, ctx: Ctx = Depends(admin_ctx)):
    return service.sales_list(ctx.session, ctx.merchant_id, max(1, min(days, 365)))


def _csv(name: str, body: str) -> Response:
    return Response(body, media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/export/stock.csv")
def export_stock(ctx: Ctx = Depends(admin_ctx)):
    return _csv("estoque.csv", service.export_stock(ctx.session, ctx.merchant_id))


@router.get("/export/sales.csv")
def export_sales(days: int = 90, ctx: Ctx = Depends(admin_ctx)):
    return _csv("vendas.csv", service.export_sales(ctx.session, ctx.merchant_id, max(1, min(days, 365))))


def _filters(date_from: date | None = None, date_to: date | None = None, q: str = "", product_id: int | None = None, category: str = "", type_id: int | None = None,
             channel: str = "", action: list[str] = Query(default=[]), user_id: int | None = None) -> activity.Filters:
    if date_from and date_to and date_from > date_to:
        date_from, date_to = date_to, date_from
    return activity.Filters(date_from=date_from, date_to=date_to, q=q.strip()[:80], product_id=product_id, category=category[:80], type_id=type_id,
                            channel=channel if channel in activity.CHANNEL_NAMES else "", actions=[a for a in action if a in activity.ACTIONS], user_id=user_id)


@router.get("/reports/options")
def report_options(ctx: Ctx = Depends(admin_ctx)):
    return activity.options(ctx.session, ctx.merchant_id)


@router.get("/reports/activity")
def report_activity(limit: int = 100, offset: int = 0, f: activity.Filters = Depends(_filters), ctx: Ctx = Depends(admin_ctx)):
    items, total = activity.rows(ctx.session, ctx.merchant_id, f, limit=max(1, min(limit, 500)), offset=max(0, offset))
    return {"items": items, "total": total, "summary": activity.summary(ctx.session, ctx.merchant_id, f)}


@router.get("/reports/activity/export")
def report_activity_export(format: str = "xlsx", f: activity.Filters = Depends(_filters), ctx: Ctx = Depends(admin_ctx)):
    name = f"acoes-em-produtos-{local_today():%Y%m%d}"
    if format == "csv":
        return _csv(f"{name}.csv", activity.to_csv(ctx.session, ctx.merchant_id, f))
    body = activity.to_xlsx(ctx.session, ctx.merchant_id, f)
    return Response(body, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f'attachment; filename="{name}.xlsx"'})


@router.post("/demo")
def add_demo(request: Request, ctx: Ctx = Depends(platform_ctx)):
    from ...demo import seed_demo

    n = seed_demo(ctx.session, request.app.state.settings.media_dir, ctx.merchant_id)
    return {"created": n}


@router.delete("/demo")
def remove_demo_data(ctx: Ctx = Depends(platform_ctx)):
    from ...demo import remove_demo

    return {"removed": remove_demo(ctx.session, ctx.merchant_id)}


@router.get("/customers")
def customers_list(q: str = "", segment: str = "", sort: str = "quentes", limit: int = 50, offset: int = 0, ctx: Ctx = Depends(platform_ctx)):
    return customers.listing(ctx.session, ctx.merchant_id, q=q[:80], segment=segment, sort=sort, limit=limit, offset=max(0, offset))


@router.get("/customers/export.csv")
def customers_export(q: str = "", segment: str = "", sort: str = "quentes", ctx: Ctx = Depends(platform_ctx)):
    return _csv("clientes.csv", customers.to_csv(ctx.session, ctx.merchant_id, q=q[:80], segment=segment, sort=sort))


@router.get("/customers/{key}/orders")
def customer_orders(key: str, ctx: Ctx = Depends(platform_ctx)):
    return {"items": customers.history(ctx.session, ctx.merchant_id, customers.phone_key(key))}
