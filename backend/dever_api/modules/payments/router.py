from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from ...core.deps import get_session
from . import service

router = APIRouter(prefix="/webhooks", tags=["pagamentos"])


@router.post("/asaas")
async def asaas_webhook(request: Request, session=Depends(get_session)):
    """Aviso de pagamento do Asaas. Autenticado pelo cabeçalho `asaas-access-token` (o token combinado no webhook)."""
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001
        body = {}
    return service.handle_asaas_event(session, request.app.state.settings, request.headers.get("asaas-access-token", ""), body if isinstance(body, dict) else {})
