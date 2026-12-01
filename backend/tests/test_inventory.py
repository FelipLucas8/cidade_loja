from datetime import timedelta

import pytest
import sqlalchemy as sa

from dever_api.core.db import utcnow
from dever_api.modules.inventory import service as inv
from dever_api.modules.inventory.models import AllocationDefault, AllocationOverride, StockMovement, StockReservation
from dever_api.modules.merchants.models import Channel
from dever_api.modules.system.models import OutboxEvent
from tests.conftest import make_shop


def online_id(session):
    return session.scalar(sa.select(Channel.id).where(Channel.code == "online"))


def rule(session, shop, mode, bp=0, fixed=0, safety=0, variant=None):
    if variant is None:
        session.add(AllocationDefault(merchant_id=shop["merchant"], channel_id=online_id(session), mode=mode, percent_bp=bp, fixed_qty=fixed, safety_qty=safety))
    else:
        session.add(AllocationOverride(merchant_id=shop["merchant"], variant_id=variant, channel_id=online_id(session), mode=mode, percent_bp=bp, fixed_qty=fixed, safety_qty=safety))
    session.flush()


def receive(session, shop, qty, variant=0, **kw):
    return inv.receive(session, shop["merchant"], shop["variants"][variant], shop["location"], qty, **kw)


def avail(session, shop, channel, variant=0):
    return inv.available(session, shop["merchant"], shop["variants"][variant], channel)


# ------------------------------------------------------------------ a fatia do e-commerce
def test_sem_regra_tudo_fica_no_balcao(session, shop):
    assert receive(session, shop, 10) == {"online": 0, "store": 10}
    assert avail(session, shop, "store") == 10 and avail(session, shop, "online") == 0


def test_trinta_por_cento_vai_para_o_ecommerce(session, shop):
    rule(session, shop, "percent", bp=3000)
    assert receive(session, shop, 10) == {"online": 3, "store": 7}
    assert receive(session, shop, 5) == {"online": 1, "store": 4}  # só as peças novas são divididas
    assert avail(session, shop, "online") == 4 and avail(session, shop, "store") == 11
    assert inv.on_hand_total(session, shop["merchant"], shop["variants"][0]) == 15


def test_excecao_do_sku_vence_o_padrao(session, shop):
    rule(session, shop, "percent", bp=5000)
    rule(session, shop, "percent", bp=1000, variant=shop["variants"][1])
    assert receive(session, shop, 10, variant=0)["online"] == 5
    assert receive(session, shop, 10, variant=1)["online"] == 1


def test_reserva_de_seguranca_fica_no_balcao(session, shop):
    rule(session, shop, "percent", bp=5000, safety=4)
    assert receive(session, shop, 6) == {"online": 2, "store": 4}  # o balcão nunca fica abaixo de 4
    assert receive(session, shop, 2) == {"online": 1, "store": 1}


def test_modo_quantidade_fixa_completa_ate_o_limite(session, shop):
    rule(session, shop, "fixed", fixed=5)
    assert receive(session, shop, 3) == {"online": 3, "store": 0}
    assert receive(session, shop, 4) == {"online": 2, "store": 2}
    assert receive(session, shop, 4) == {"online": 0, "store": 4}


def test_modo_tudo_respeita_a_seguranca(session, shop):
    rule(session, shop, "all", safety=2)
    assert receive(session, shop, 5) == {"online": 3, "store": 2}


def test_arredonda_para_baixo_e_nunca_passa_do_total(session, shop):
    rule(session, shop, "percent", bp=3333)
    assert receive(session, shop, 2) == {"online": 0, "store": 2}
    rule2 = session.get(AllocationDefault, (shop["merchant"], online_id(session)))
    rule2.percent_bp = 10000
    session.flush()
    assert receive(session, shop, 4) == {"online": 4, "store": 0}


def test_entrada_zero_ou_negativa_e_recusada(session, shop):
    with pytest.raises(inv.InventoryError):
        receive(session, shop, 0)


# ------------------------------------------------------------------ canais não disputam a mesma peça
def test_online_nao_vende_peca_do_balcao(session, shop):
    rule(session, shop, "percent", bp=2000)
    receive(session, shop, 10)  # online 2, balcão 8
    with pytest.raises(inv.InsufficientStock):
        inv.reserve(session, shop["merchant"], shop["variants"][0], "online", 3)
    inv.reserve(session, shop["merchant"], shop["variants"][0], "online", 2)
    assert avail(session, shop, "online") == 0 and avail(session, shop, "store") == 8


# ------------------------------------------------------------------ reserva, venda, liberação, expiração
def test_reservar_vender_e_conferir_o_livro_razao(session, shop):
    rule(session, shop, "percent", bp=5000)
    receive(session, shop, 10)
    r = inv.reserve(session, shop["merchant"], shop["variants"][0], "online", 3, ref_type="order_item", ref_id=1)
    assert avail(session, shop, "online") == 2 and inv.on_hand_total(session, shop["merchant"], shop["variants"][0]) == 10  # reservar não tira do estoque
    inv.commit_reservation(session, r.id)
    assert avail(session, shop, "online") == 2 and inv.on_hand_total(session, shop["merchant"], shop["variants"][0]) == 7
    assert session.scalar(sa.select(StockMovement.delta).where(StockMovement.reason == "sale")) == -3
    assert inv.reconcile(session, shop["merchant"]) == []
    with pytest.raises(inv.InventoryError):
        inv.commit_reservation(session, r.id)  # não vende duas vezes


def test_cancelar_antes_de_pagar_libera_a_peca(session, shop):
    receive(session, shop, 4)
    r = inv.reserve(session, shop["merchant"], shop["variants"][0], "store", 4)
    assert avail(session, shop, "store") == 0
    inv.release_reservation(session, r.id)
    assert avail(session, shop, "store") == 4
    assert session.get(StockReservation, r.id).status == "released"


def test_reservas_vencidas_sao_liberadas(session, shop):
    receive(session, shop, 5)
    t0 = utcnow()
    old = inv.reserve(session, shop["merchant"], shop["variants"][0], "store", 2, ttl=timedelta(hours=24), now=t0 - timedelta(hours=30))
    fresh = inv.reserve(session, shop["merchant"], shop["variants"][0], "store", 1, ttl=timedelta(hours=24), now=t0)
    assert inv.expire_due(session, now=t0) == 1
    assert session.get(StockReservation, old.id).status == "expired" and session.get(StockReservation, fresh.id).status == "active"
    assert avail(session, shop, "store") == 4


def test_nao_reserva_mais_do_que_existe_nem_a_ultima_peca_duas_vezes(session, shop):
    receive(session, shop, 1)
    inv.reserve(session, shop["merchant"], shop["variants"][0], "store", 1)
    with pytest.raises(inv.InsufficientStock):
        inv.reserve(session, shop["merchant"], shop["variants"][0], "store", 1)


def test_nao_deixa_tirar_peca_que_esta_reservada(session, shop):
    receive(session, shop, 5)
    inv.reserve(session, shop["merchant"], shop["variants"][0], "store", 4)
    with pytest.raises(inv.InsufficientStock):
        inv.adjust(session, shop["merchant"], shop["variants"][0], shop["location"], "store", -2, reason="damage")
    inv.adjust(session, shop["merchant"], shop["variants"][0], shop["location"], "store", -1, reason="damage")
    assert avail(session, shop, "store") == 0


def test_com_dois_lugares_reserva_no_que_tem_peca(session, shop):
    from dever_api.modules.merchants.models import Location

    deposito = Location(merchant_id=shop["merchant"], name="Depósito", kind="warehouse")
    session.add(deposito)
    session.flush()
    receive(session, shop, 1)
    inv.receive(session, shop["merchant"], shop["variants"][0], deposito.id, 6)
    r = inv.reserve(session, shop["merchant"], shop["variants"][0], "store", 5)
    assert session.get(inv.StockBucket, r.bucket_id).location_id == deposito.id


def test_devolucao_volta_para_o_canal_da_venda(session, shop):
    rule(session, shop, "percent", bp=5000)
    receive(session, shop, 4)
    r = inv.reserve(session, shop["merchant"], shop["variants"][0], "online", 1)
    inv.commit_reservation(session, r.id)
    assert avail(session, shop, "online") == 1
    inv.give_back(session, shop["merchant"], shop["variants"][0], shop["location"], "online", 1, ref_type="order", ref_id=9)
    assert avail(session, shop, "online") == 2
    assert inv.reconcile(session, shop["merchant"]) == []


# ------------------------------------------------------------------ remanejamento
def test_remanejar_nao_muda_o_total_e_nao_mexe_em_peca_reservada(session, shop):
    receive(session, shop, 10)
    v, m, loc = shop["variants"][0], shop["merchant"], shop["location"]
    inv.reserve(session, m, v, "store", 6)
    assert inv.reallocate(session, m, v, loc, "store", "online", 4) == 4
    assert inv.on_hand_total(session, m, v) == 10 and avail(session, shop, "online") == 4
    with pytest.raises(inv.InsufficientStock):
        inv.reallocate(session, m, v, loc, "store", "online", 1)  # as 6 restantes do balcão estão reservadas
    assert inv.reconcile(session, m) == []


def test_rebalancear_depois_de_vendas_no_balcao(session, shop):
    v, m, loc = shop["variants"][0], shop["merchant"], shop["location"]
    receive(session, shop, 10)  # sem regra: tudo no balcão
    rule(session, shop, "percent", bp=3000)
    assert inv.rebalance_to_target(session, m, v, loc) == 3
    assert avail(session, shop, "online") == 3 and avail(session, shop, "store") == 7
    inv.adjust(session, m, v, loc, "store", -2, reason="sale")  # vendeu 2 no balcão
    assert inv.rebalance_to_target(session, m, v, loc) == -1  # 30% de 8 = 2: devolve 1 ao balcão
    assert avail(session, shop, "online") == 2
    assert inv.rebalance_to_target(session, m, v, loc) == 0  # já está no alvo
    assert inv.reconcile(session, m) == []


# ------------------------------------------------------------------ integridade
def test_repetir_o_mesmo_pedido_da_api_nao_duplica(session, shop):
    rule(session, shop, "percent", bp=3000)
    receive(session, shop, 10, idempotency_key="nf-123")
    receive(session, shop, 10, idempotency_key="nf-123")
    assert inv.on_hand_total(session, shop["merchant"], shop["variants"][0]) == 10


def test_livro_razao_sempre_bate_com_o_estoque(session, shop):
    rule(session, shop, "percent", bp=4000, safety=1)
    v, m, loc = shop["variants"][0], shop["merchant"], shop["location"]
    receive(session, shop, 12)
    r1 = inv.reserve(session, m, v, "online", 2)
    inv.commit_reservation(session, r1.id)
    r2 = inv.reserve(session, m, v, "store", 3)
    inv.release_reservation(session, r2.id)
    receive(session, shop, 7)
    inv.reallocate(session, m, v, loc, "store", "online", 1)
    inv.adjust(session, m, v, loc, "store", -1, reason="count")
    inv.rebalance_to_target(session, m, v, loc)
    assert inv.reconcile(session, m) == []
    soma = session.scalar(sa.select(sa.func.sum(StockMovement.delta)).where(StockMovement.merchant_id == m))
    assert soma == inv.on_hand_total(session, m, v)


def test_lojas_diferentes_nao_enxergam_o_estoque_uma_da_outra(session, shop):
    outra = make_shop(session, "loja-b")
    receive(session, shop, 5)
    assert inv.available(session, outra["merchant"], outra["variants"][0], "store") == 0
    assert inv.available(session, shop["merchant"], outra["variants"][0], "store") == 0  # SKU de outra loja não aparece


def test_cada_mudanca_avisa_o_resto_do_sistema(session, shop):
    rule(session, shop, "percent", bp=5000)
    receive(session, shop, 4)
    r = inv.reserve(session, shop["merchant"], shop["variants"][0], "online", 1)
    inv.commit_reservation(session, r.id)
    tipos = [e.event_type for e in session.scalars(sa.select(OutboxEvent).order_by(OutboxEvent.id))]
    assert tipos.count("stock.changed") == 2 and "stock.reserved" in tipos and "stock.sold" in tipos
    assert all(e.published_at is None for e in session.scalars(sa.select(OutboxEvent)))
