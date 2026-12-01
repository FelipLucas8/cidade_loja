"""Ponto de entrada da API. `uvicorn dever_api.main:app` sobe tudo.

Cada módulo (merchants, catalog, inventory, orders, reports) traz o seu router; aqui só se liga tudo.
"""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

import sqlalchemy as sa
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .core.config import Settings
from .core.db import make_engine
from .core.errors import AppError
from .core.security import SessionSigner
from .lib import cep as cep_lib
from .modules.catalog import router as catalog
from .modules.inventory import router as inventory
from .modules.inventory import service as inv
from .modules.merchants import router as merchants
from .modules.messaging import router as messaging
from .modules.messaging import service as messaging_service
from .modules.orders import router as orders
from .modules.partners import router as partners
from .modules.payments import asaas as asaas_client
from .modules.payments import router as payments
from .modules.orders import service as order_service
from .modules.reports import router as reports

log = logging.getLogger("dever")
PREFIX = "/api/v1"


def run_jobs_once(engine, settings: Settings | None = None) -> dict:
    """Libera pedidos não pagos vencidos e reservas esquecidas e envia as mensagens de compra (modo automático).
    Pode ser chamada de um agendador externo também."""
    settings = settings or Settings.load()
    with Session(engine) as s:
        try:
            n = order_service.expire_unpaid(s)
            r = inv.expire_due(s)
            w = messaging_service.send_pending(s, settings)
            s.commit()
            return {"orders_expired": n, "reservations_expired": r, "whatsapp_sent": w["sent"], "whatsapp_failed": w["failed"]}
        except Exception:
            s.rollback()
            raise


async def _job_loop(app: FastAPI):
    while True:
        await asyncio.sleep(300)
        try:
            await asyncio.get_running_loop().run_in_executor(None, run_jobs_once, app.state.engine, app.state.settings)
        except Exception:  # a tarefa nunca derruba a API
            log.exception("falha na tarefa agendada")


def create_app(settings: Settings | None = None, **override) -> FastAPI:
    settings = settings or Settings.load(**override)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        task = asyncio.create_task(_job_loop(app)) if settings.run_jobs else None
        yield
        if task:
            task.cancel()

    app = FastAPI(title="Dever Plataforma", version="1.0.0", lifespan=lifespan, docs_url=None if settings.cookie_secure else f"{PREFIX}/docs", openapi_url=None if settings.cookie_secure else f"{PREFIX}/openapi.json", redoc_url=None)
    app.state.settings = settings
    app.state.engine = make_engine(settings.database_url, pool_pre_ping=True)
    app.state.signer = SessionSigner(settings.session_secret, settings.session_hours * 3600)
    app.state.cep_lookup = cep_lib.lookup  # os testes trocam por uma versão sem internet
    app.state.asaas_http = asaas_client.http_request  # idem para o Asaas

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return JSONResponse({"detail": exc.message}, status_code=exc.status)

    @app.exception_handler(inv.InventoryError)
    async def _inv_error(_: Request, exc: inv.InventoryError):
        return JSONResponse({"detail": str(exc)}, status_code=409)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(x) for x in first.get("loc", [])[1:]) or "dados"
        return JSONResponse({"detail": f"Confira o campo '{field}': {first.get('msg', 'valor inválido')}."}, status_code=422)

    for mod in (merchants.router, catalog.admin, catalog.public, inventory.router, orders.admin, orders.public, reports.router, messaging.admin, messaging.public, partners.router, payments.router):
        app.include_router(mod, prefix=PREFIX)

    @app.get(f"{PREFIX}/health", tags=["sistema"])
    def health():
        with app.state.engine.connect() as c:
            c.execute(sa.text("SELECT 1"))
        return {"ok": True}

    settings.media_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/media", StaticFiles(directory=str(settings.media_dir)), name="media")
    return app


app = create_app()
