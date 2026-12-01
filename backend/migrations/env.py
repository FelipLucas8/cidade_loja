from __future__ import annotations

from alembic import context

import dever_api.models  # noqa: F401  (registra todas as tabelas)
from dever_api.core.config import database_url
from dever_api.core.db import Base, make_engine

config = context.config
target_metadata = Base.metadata


def run_offline() -> None:
    """Gera o SQL sem conectar (alembic upgrade head --sql). Útil para revisar antes de rodar no servidor."""
    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"}, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    engine = config.attributes.get("connection") or make_engine(database_url())
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
