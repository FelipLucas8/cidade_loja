"""Horário de Brasília para o que a pessoa vê (datas de entrega, 'hoje', gráficos por dia). O banco guarda UTC."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo

    LOCAL_TZ = ZoneInfo("America/Sao_Paulo")
except Exception:  # Windows sem o pacote tzdata: Brasília sem horário de verão (o Brasil não usa mais)
    LOCAL_TZ = timezone(timedelta(hours=-3))


def to_local(dt: datetime) -> datetime:
    return dt.astimezone(LOCAL_TZ)


def local_today() -> date:
    return datetime.now(LOCAL_TZ).date()
