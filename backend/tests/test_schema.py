import subprocess
import sys
from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy.dialects import mssql, postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.schema import CreateIndex, CreateTable

from dever_api.core.db import Base, utcnow
from dever_api.modules.catalog.models import Variant
from dever_api.modules.inventory.models import AllocationDefault, StockBucket
from dever_api.modules.merchants.models import Channel, Merchant
from dever_api.modules.orders.models import Checkout, Order
from dever_api.modules.payments.models import Payment, PaymentSplit
from tests.conftest import make_shop

BACKEND = Path(__file__).resolve().parents[1]


def test_todas_as_tabelas_existem():
    tabelas = set(Base.metadata.tables)
    assert {"merchants", "locations", "variants", "stock_buckets", "stock_movements", "stock_reservations", "allocation_defaults",
            "allocation_overrides", "orders", "order_items", "checkouts", "payments", "payment_splits", "outbox_events", "audit_log"} <= tabelas
    assert len(tabelas) == 34


def test_ddl_compila_para_sql_server_e_postgresql():
    for dialect in (mssql.dialect(), postgresql.dialect()):
        for t in Base.metadata.sorted_tables:
            ddl = str(CreateTable(t).compile(dialect=dialect))
            assert "CREATE TABLE" in ddl
            for ix in t.indexes:
                str(CreateIndex(ix).compile(dialect=dialect))


def test_sql_server_usa_unicode_e_datetime2():
    ddl = str(CreateTable(Base.metadata.tables["merchants"]).compile(dialect=mssql.dialect()))
    assert "NVARCHAR" in ddl and "VARCHAR(" not in ddl.replace("NVARCHAR(", "")
    assert "DATETIME2" in ddl


def test_nomes_de_restricao_cabem_no_postgresql():
    """PostgreSQL corta identificadores em 63 caracteres; nomes longos demais viram ambiguidade."""
    nomes = []
    for t in Base.metadata.tables.values():
        nomes += [c.name for c in t.constraints if c.name] + [i.name for i in t.indexes]
    longos = [n for n in nomes if len(str(n)) > 63]
    assert not longos, longos


def test_nenhum_cascade_nem_unique_em_coluna_nula():
    for t in Base.metadata.tables.values():
        for fk in t.foreign_key_constraints:
            assert not fk.ondelete and not fk.onupdate, (t.name, fk.name)
        for c in t.constraints:
            if isinstance(c, sa.UniqueConstraint):
                assert all(not col.nullable for col in c.columns), (t.name, c.name)


def test_toda_tabela_de_negocio_carrega_merchant_id():
    globais = {"merchants", "channels", "users", "platform_settings", "checkouts", "payments", "alembic_version", "product_types"}
    # checkouts e payments são do cliente (podem juntar várias lojas); o merchant_id mora em orders e payment_splits
    for nome, t in Base.metadata.tables.items():
        if nome in globais or nome in ("merchant_profiles", "memberships", "merchant_channels", "allocation_defaults"):
            continue
        assert "merchant_id" in t.c, nome


def test_migracao_cria_o_mesmo_esquema_e_nao_deixa_diferenca(tmp_path):
    url = f"sqlite:///{tmp_path / 'mig.db'}"
    env = {"DATABASE_URL": url, "PATH": "/usr/bin:/usr/local/bin"}
    run = lambda *a: subprocess.run([sys.executable, "-m", "alembic", *a], cwd=BACKEND, env={**env}, capture_output=True, text=True)
    up = run("upgrade", "head")
    assert up.returncode == 0, up.stderr
    chk = run("check")
    assert chk.returncode == 0, chk.stdout + chk.stderr
    eng = sa.create_engine(url)
    with eng.connect() as c:
        assert {r[0] for r in c.execute(sa.text("SELECT code FROM channels"))} == {"store", "online"}
    down = run("downgrade", "base")
    assert down.returncode == 0, down.stderr


# ------------------------------------------------------------------ integridade que o banco garante sozinho
def test_estoque_de_uma_loja_nao_aponta_para_sku_de_outra(session, shop):
    outra = make_shop(session, "loja-b")
    online = session.scalar(sa.select(Channel.id).where(Channel.code == "store"))
    session.add(StockBucket(merchant_id=outra["merchant"], variant_id=shop["variants"][0], location_id=outra["location"], channel_id=online))
    with pytest.raises(IntegrityError):
        session.flush()


def test_sku_repetido_so_na_mesma_loja(session, shop):
    outra = make_shop(session, "loja-b")  # mesmo SKU 'CAM-P' em outra loja é permitido
    assert outra["variants"]
    session.add(Variant(product_id=shop["product"], merchant_id=shop["merchant"], sku="CAM-P"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_regras_de_quantidade_valem_no_banco(session, shop):
    store = session.scalar(sa.select(Channel.id).where(Channel.code == "store"))
    base = dict(merchant_id=shop["merchant"], variant_id=shop["variants"][0], location_id=shop["location"], channel_id=store)
    for bad in ({"on_hand": -1}, {"on_hand": 2, "reserved": 3}, {"on_hand": 1, "reserved": -1}):
        session.add(StockBucket(**base, **bad))
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()
        shop = make_shop(session, f"x{abs(hash(str(bad)))}")  # volta a ter dados depois do rollback
        base = dict(merchant_id=shop["merchant"], variant_id=shop["variants"][0], location_id=shop["location"], channel_id=store)


def test_percentual_fora_de_0_a_100_e_recusado(session, shop):
    online = session.scalar(sa.select(Channel.id).where(Channel.code == "online"))
    session.add(AllocationDefault(merchant_id=shop["merchant"], channel_id=online, mode="percent", percent_bp=10001))
    with pytest.raises(IntegrityError):
        session.flush()


def test_divisao_do_pagamento_tem_que_fechar_a_conta(session, shop):
    online = session.scalar(sa.select(Channel.id).where(Channel.code == "online"))
    co = Checkout(token="tok1")
    session.add(co)
    session.flush()
    o = Order(merchant_id=shop["merchant"], checkout_id=co.id, channel_id=online, order_no=1, total_cents=10000)
    pay = Payment(checkout_id=co.id, amount_cents=10000)
    session.add_all([o, pay])
    session.flush()
    session.add(PaymentSplit(payment_id=pay.id, order_id=o.id, merchant_id=shop["merchant"], gross_cents=10000, fee_cents=1000, net_cents=8000))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_numero_do_pedido_e_unico_por_loja(session, shop):
    online = session.scalar(sa.select(Channel.id).where(Channel.code == "online"))
    co = Checkout(token="tok2")
    session.add(co)
    session.flush()
    session.add(Order(merchant_id=shop["merchant"], checkout_id=co.id, channel_id=online, order_no=7))
    session.flush()
    session.add(Order(merchant_id=shop["merchant"], checkout_id=co.id, channel_id=online, order_no=7))
    with pytest.raises(IntegrityError):
        session.flush()


def test_datas_voltam_com_fuso_utc(session, shop):
    m = session.get(Merchant, shop["merchant"])
    session.expire(m)
    assert m.created_at.tzinfo is not None and m.created_at.utcoffset().total_seconds() == 0
