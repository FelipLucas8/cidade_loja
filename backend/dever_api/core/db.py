"""Base dos modelos e tipos portáteis entre SQL Server, PostgreSQL e SQLite.

Regras que mantêm o banco portátil:
- Texto sempre Unicode (NVARCHAR no SQL Server), senão acento e emoji quebram.
- Dinheiro sempre em centavos (inteiro). Nunca float.
- Datas sempre em UTC. No banco ficam sem fuso; ao ler voltam com fuso UTC.
- Nenhum UNIQUE sobre coluna que aceita NULL (SQL Server e PostgreSQL tratam NULL diferente).
- Nenhum ON DELETE CASCADE (SQL Server recusa caminhos múltiplos). Apagar = marcar como inativo.
"""
from __future__ import annotations

from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import event
from sqlalchemy.dialects import mssql
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase

NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = sa.MetaData(naming_convention=NAMING)


class UTCDateTime(sa.TypeDecorator):
    """Guarda UTC sem fuso (DATETIME2 no SQL Server) e devolve datetime com fuso UTC."""

    impl = sa.DateTime
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "mssql":
            return dialect.type_descriptor(mssql.DATETIME2())
        return dialect.type_descriptor(sa.DateTime())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            return value
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        return None if value is None else value.replace(tzinfo=timezone.utc)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def enable_sqlite_foreign_keys(engine: Engine) -> None:
    """SQLite ignora chaves estrangeiras se não ligar o PRAGMA. SQL Server e PostgreSQL já cobram sempre."""
    if engine.dialect.name != "sqlite":
        return

    @event.listens_for(engine, "connect")
    def _on_connect(dbapi_conn, _record):  # pragma: no cover - exercitado pelos testes
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()


def make_engine(url: str, **kw) -> Engine:
    engine = sa.create_engine(url, future=True, **kw)
    enable_sqlite_foreign_keys(engine)
    return engine
