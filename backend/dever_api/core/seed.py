"""Dados de referência que o sistema precisa para funcionar (iguais em qualquer instalação)."""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ..modules.merchants.models import Channel

CHANNELS = (
    ("store", "Balcão da loja", "physical"),
    ("online", "E-commerce", "online"),
)


def seed_channels(session: Session) -> None:
    have = set(session.scalars(sa.select(Channel.code)))
    for code, name, kind in CHANNELS:
        if code not in have:
            session.add(Channel(code=code, name=name, kind=kind))
    session.flush()
