"""Várias vendas ao mesmo tempo disputando poucas peças. Só faz sentido em banco com conexões simultâneas de verdade."""
from concurrent.futures import ThreadPoolExecutor

import pytest
import sqlalchemy as sa
from sqlalchemy.orm import Session

from dever_api.modules.inventory import service as inv
from dever_api.modules.inventory.models import StockReservation
from tests.conftest import make_shop


@pytest.fixture()
def real_db_only(engine):
    if engine.dialect.name == "sqlite":
        pytest.skip("SQLite não tem escritas simultâneas; rode com TEST_DATABASE_URL de PostgreSQL ou SQL Server")


def test_vinte_clientes_disputam_cinco_pecas(engine, real_db_only):
    with Session(engine) as s:
        from dever_api.core.seed import seed_channels

        seed_channels(s)
        shop = make_shop(s)
        inv.receive(s, shop["merchant"], shop["variants"][0], shop["location"], 5)
        s.commit()

    def buy(_):
        with Session(engine) as s:
            try:
                inv.reserve(s, shop["merchant"], shop["variants"][0], "store", 1)
                s.commit()
                return True
            except inv.InsufficientStock:
                s.rollback()
                return False

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(buy, range(20)))
    assert sum(results) == 5  # nem 4, nem 6: exatamente as peças que existem
    with Session(engine) as s:
        assert inv.available(s, shop["merchant"], shop["variants"][0], "store") == 0
        assert s.scalar(sa.select(sa.func.count()).select_from(StockReservation)) == 5
        assert inv.reconcile(s, shop["merchant"]) == []
