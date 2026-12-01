"""Importação do banco do sistema antigo (um dump real, gerado pelo sistema antigo, fica em tests/fixtures)."""
import shutil
import sqlite3
from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy.orm import Session

from dever_api.core.errors import AppError
from dever_api.legacy_import import import_legacy
from dever_api.modules.catalog.models import Product, Variant
from dever_api.modules.inventory import service as inv
from dever_api.modules.merchants import service as merchants
from dever_api.modules.orders import service as orders
from dever_api.modules.orders.models import Order

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture()
def legacy(tmp_path):
    data = tmp_path / "data"
    (data / "media").mkdir(parents=True)
    con = sqlite3.connect(data / "estoque.db")
    con.executescript((FIX / "legacy_dump.sql").read_text(encoding="utf-8"))
    for (name,) in con.execute("SELECT original FROM photos UNION SELECT main FROM photos"):
        shutil.copy(FIX / "foto.jpg", data / "media" / name)
    con.commit()
    con.close()
    return data


@pytest.fixture()
def shop(session):
    return merchants.bootstrap(session, email="dono@dever.test", password="senha-de-teste-1", name="Felipe", store_name="Dever")


def run(session, legacy, tmp_path, **kw):
    return import_legacy(session, legacy, tmp_path / "media", **kw)


def test_importa_produtos_pedidos_e_o_estoque_fecha(session, shop, legacy, tmp_path):
    rep = run(session, legacy, tmp_path)
    assert rep["products"] == 3 and rep["demo_skipped"] == 14 and rep["orders"] == 5 and rep["variants"] == 5
    assert inv.reconcile(session, shop.id) == []
    prods = {p.name: p for p in session.scalars(sa.select(Product).where(Product.merchant_id == shop.id))}
    assert set(prods) == {"Camiseta Dever preta", "Boné Dever", "Camiseta sem foto", "Produto removido (histórico)"}
    assert prods["Camiseta sem foto"].low_stock_threshold == 1 and prods["Boné Dever"].low_stock_threshold is None
    assert all(p.published_online for n, p in prods.items() if "histórico" not in n)
    assert len(list((tmp_path / "media").iterdir())) == 4  # duas fotos (original e tratada) de dois produtos


def test_saldo_inclui_pecas_reservadas_e_vendas_antigas(session, shop, legacy, tmp_path):
    run(session, legacy, tmp_path)
    shirt = session.scalar(sa.select(Product).where(Product.name == "Camiseta Dever preta"))
    by = {v.option1: v for v in session.scalars(sa.select(Variant).where(Variant.product_id == shirt.id))}
    # P: 4 entraram, 1 vendido (pedido entregue), 1 reservado (pedido 5)  → 3 no estoque, 1 reservado
    assert inv.on_hand_total(session, shop.id, by["P"].id) == 3
    # M: 6 entraram e 2 foram vendidos no balcão → 4
    assert inv.on_hand_total(session, shop.id, by["M"].id) == 4
    # G: 5 entraram, 2 reservados (pedido 2, ainda não pago) → 5 no estoque, 3 livres
    assert inv.on_hand_total(session, shop.id, by["G"].id) == 5
    assert inv.available(session, shop.id, by["G"].id, "online") == 3
    assert inv.available(session, shop.id, by["P"].id, "online") == 2


def test_link_do_pedido_antigo_continua_funcionando(session, shop, legacy, tmp_path):
    run(session, legacy, tmp_path)
    con = sqlite3.connect(legacy / "estoque.db")
    token, status = con.execute("SELECT token, status FROM orders WHERE status = 'entregue'").fetchone()
    t = orders.tracking(session, token)
    o = t["orders"][0]
    assert o["status"] == "entregue" and o["courier"] == "Carlos Moto" and o["eta"] == "sexta, 20/11, à tarde" and len(o["items"]) == 2
    assert [e["status"] for e in o["events"]][:2] == ["aguardando_pagamento", "pago"]
    assert t["customer"]["name"] == "Maria Souza" and t["address"]["city"] == "Sorocaba"
    ret = con.execute("SELECT token FROM orders WHERE status = 'devolvido'").fetchone()[0]
    assert orders.tracking(session, ret)["orders"][0]["return_requested"] is True


def test_pedido_aguardando_pagamento_pode_ser_confirmado_depois_da_importacao(session, shop, legacy, tmp_path):
    run(session, legacy, tmp_path)
    con = sqlite3.connect(legacy / "estoque.db")
    open_no = con.execute("SELECT id FROM orders WHERE status = 'aguardando_pagamento' AND paid_reported_at IS NULL").fetchone()[0]
    order = session.scalar(sa.select(Order).where(Order.merchant_id == shop.id, Order.order_no == open_no))
    shirt = session.scalar(sa.select(Product).where(Product.name == "Camiseta Dever preta"))
    g = session.scalar(sa.select(Variant).where(Variant.product_id == shirt.id, Variant.option1 == "G"))
    assert orders.tracking(session, session.scalar(sa.text("select token from checkouts where id = :i"), {"i": order.checkout_id}))["pix"]["code"].startswith("000201")
    done = orders.confirm_payment(session, shop.id, None, order.id)
    assert done["status"] == "pago"
    assert inv.on_hand_total(session, shop.id, g.id) == 3 and inv.available(session, shop.id, g.id, "online") == 3
    assert inv.reconcile(session, shop.id) == []


def test_pedido_do_item_sem_variante_vai_para_produto_de_historico(session, shop, legacy, tmp_path):
    run(session, legacy, tmp_path)
    removed = session.scalar(sa.select(Product).where(Product.name == "Produto removido (histórico)"))
    assert removed is not None and removed.active is False and removed.published_online is False


def test_configuracoes_da_loja_vem_junto(session, shop, legacy, tmp_path):
    run(session, legacy, tmp_path)
    prof = merchants.profile_dict(session, shop.id, admin=True)
    assert prof["store_name"] == "Dever" and prof["whatsapp"] == "5515999991234" and prof["pix_key"] == "52998224725"
    assert prof["seller"]["name"] == "Felipe Souza" and prof["seller"]["doc_kind"] == "CPF" and prof["delivery_fee_cents"] == 1500


def test_relatorio_mantem_o_historico_de_vendas(session, shop, legacy, tmp_path):
    from dever_api.modules.reports import service as reports

    run(session, legacy, tmp_path)
    d = reports.dashboard(session, shop.id)
    # balcão 2×89,90 + pedido entregue (89,90 + 59,90); a devolução (2×59,90) anula a venda do pedido devolvido
    assert d["revenue_cents"] == 2 * 8990 + 8990 + 5990 + 2 * 5990 - 2 * 5990
    assert {c["name"] for c in d["channels"]} == {"Loja física", "Loja online"}


def test_nao_importa_duas_vezes_na_mesma_loja(session, shop, legacy, tmp_path):
    run(session, legacy, tmp_path)
    with pytest.raises(AppError) as e:
        run(session, legacy, tmp_path)
    assert "já tem produtos" in e.value.message


def test_pasta_errada_da_erro_claro(session, shop, tmp_path):
    with pytest.raises(AppError) as e:
        import_legacy(session, tmp_path, tmp_path / "media")
    assert "estoque.db" in e.value.message


def test_com_exemplos_traz_tambem_os_produtos_de_exemplo(session, shop, legacy, tmp_path):
    rep = run(session, legacy, tmp_path, with_demo=True)
    assert rep["products"] == 17 and inv.reconcile(session, shop.id) == []
