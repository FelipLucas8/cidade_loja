"""Atalhos de colunas usados por todos os módulos, para o esquema ficar uniforme."""
from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import mapped_column

from .db import UTCDateTime, utcnow


def pk():
    return mapped_column(sa.Integer, primary_key=True, autoincrement=True)


def text(n: int, *, null: bool = False, default: str | None = "", **kw):
    """Texto curto Unicode. Por padrão não aceita NULL e começa vazio."""
    if null:
        return mapped_column(sa.Unicode(n), nullable=True, **kw)
    return mapped_column(sa.Unicode(n), nullable=False, default=default, **kw)


def long_text(*, null: bool = False):
    return mapped_column(sa.UnicodeText, nullable=null, default=None if null else "")


def money(*, null: bool = False, default: int | None = 0):
    return mapped_column(sa.Integer, nullable=null, default=None if null else default)


def qty(default: int = 0):
    return mapped_column(sa.Integer, nullable=False, default=default)


def flag(default: bool = False):
    return mapped_column(sa.Boolean, nullable=False, default=default)


def created():
    return mapped_column(UTCDateTime, nullable=False, default=utcnow)


def when(*, null: bool = True):
    return mapped_column(UTCDateTime, nullable=null)


def updated():
    return mapped_column(UTCDateTime, nullable=False, default=utcnow, onupdate=utcnow)


def fk(target: str, *, null: bool = False, index: bool = True):
    return mapped_column(sa.Integer, sa.ForeignKey(target), nullable=null, index=index)
