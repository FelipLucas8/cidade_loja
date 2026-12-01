"""Asaas: Pix com confirmação automática.

Usamos o QR Code ESTÁTICO do Asaas (`POST /v3/pix/qrCodes/static`): ele não exige cadastrar o cliente (o Asaas
pediria CPF/CNPJ de quem paga, e o checkout da loja não coleta CPF). Quando o cliente paga, o Asaas cria a cobrança
sozinho e avisa por webhook (`PAYMENT_RECEIVED`) com o campo `pixQrCodeId`, que é o `provider_ref` do nosso pagamento.

A chamada HTTP é uma função que os testes trocam por uma versão sem internet (mesmo padrão do WhatsApp).
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

BASES = {"sandbox": "https://api-sandbox.asaas.com/v3", "production": "https://api.asaas.com/v3"}
USER_AGENT = "dever-plataforma/1.0"


def ready(settings) -> bool:
    """Só liga o Asaas se tudo estiver configurado; senão o checkout segue com o Pix manual."""
    return bool(settings.asaas_api_key and settings.asaas_pix_key and settings.asaas_webhook_token and settings.asaas_env in BASES)


def http_request(method: str, url: str, headers: dict, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={**headers, "Content-Type": "application/json", "User-Agent": USER_AGENT}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310  (endereço fixo do Asaas)
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            errs = json.loads(e.read().decode()).get("errors") or []
            detail = "; ".join(x.get("description", "") for x in errs)
        except Exception:  # noqa: BLE001
            detail = ""
        raise RuntimeError(f"O Asaas recusou ({e.code}). {detail}".strip()) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Sem conexão com o Asaas: {e.reason}") from None


def create_pix_qr(settings, *, value_cents: int, description: str, ttl_seconds: int | None, http: Callable = http_request) -> dict:
    """Cria o QR Code Pix do valor exato. Devolve {'id', 'payload'} (payload = Pix copia e cola)."""
    body = {"addressKey": settings.asaas_pix_key, "description": description[:140], "value": round(value_cents / 100, 2), "format": "ALL"}
    if ttl_seconds and ttl_seconds > 0:
        body["expirationSeconds"] = int(ttl_seconds)
    res = http("POST", f"{BASES[settings.asaas_env]}/pix/qrCodes/static", {"access_token": settings.asaas_api_key}, body)
    code, payload = str(res.get("id") or ""), str(res.get("payload") or "")
    if not code or not payload.startswith("000201"):  # todo "copia e cola" do Pix começa assim
        raise RuntimeError("Resposta inesperada do Asaas ao criar o QR Code.")
    return {"id": code, "payload": payload}
