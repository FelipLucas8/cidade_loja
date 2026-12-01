"""Validações e limpezas de texto brasileiras. A tela também aplica máscaras, mas quem decide é o servidor."""
from __future__ import annotations

import re

from ..lib import pix
from .errors import AppError

NAME_RE = re.compile(r"[^A-Za-zÀ-ÖØ-öø-ÿ' .-]+")


def digits(text: str | None) -> str:
    return re.sub(r"\D", "", text or "")


def clean_person(text: str) -> str:
    """Nome de pessoa: só letras, espaço, apóstrofo, ponto e hífen."""
    return re.sub(r"\s+", " ", NAME_RE.sub("", text or "")).strip()[:80]


def clean_text(text: str | None, limit: int) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()[:limit]


def clean_handle(text: str) -> str:
    """@usuario do Instagram (aceita colar o link inteiro)."""
    t = (text or "").strip().lower()
    t = re.sub(r"^https?://(www\.)?instagram\.com/", "", t).split("?")[0].strip("/")
    return re.sub(r"[^a-z0-9._]", "", t)[:30]


def clean_url(text: str) -> str:
    t = (text or "").strip().lower().replace(" ", "")
    if t and not t.startswith(("http://", "https://")):
        t = "https://" + t
    return t.rstrip("/")[:200]


def valid_phone(d: str) -> bool:
    """Telefone brasileiro só com números: DDD (11 a 99) + 8 dígitos (fixo) ou 9 dígitos começando em 9 (celular)."""
    if len(d) not in (10, 11) or not d.isdigit() or not (11 <= int(d[:2]) <= 99):
        return False
    return d[2] == "9" if len(d) == 11 else d[2] in "2345"


def valid_house_number(text: str) -> bool:
    t = (text or "").strip().upper()
    return bool(re.fullmatch(r"\d{1,6}[A-Z]?|S/?N|\d{1,6}[-/]\d{1,4}", t))


def valid_email(text: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", text or ""))


def doc_kind(d: str) -> str | None:
    """'CPF' ou 'CNPJ' se os dígitos formam um documento válido, senão None."""
    if len(d) == 11 and pix._cpf_ok(d):
        return "CPF"
    if len(d) == 14 and pix._cnpj_ok(d):
        return "CNPJ"
    return None


def fmt_doc(d: str) -> str:
    if len(d) == 11:
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
    if len(d) == 14:
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    return d


def require(cond: bool, message: str) -> None:
    if not cond:
        raise AppError(message, 422)


def size_key(size: str):
    """Ordena tamanhos: PP, P, M, G, GG... e depois números."""
    order = ["PP", "P", "M", "G", "GG", "XG", "XGG", "ÚNICO", "UNICO"]
    up = size.upper()
    if up in order:
        return (0, order.index(up), up)
    m = re.match(r"\d+", up)
    return (1, int(m.group()) if m else 0, up)
