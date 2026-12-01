"""Lojas parceiras: a Cidade Loja vende, o parceiro só enxerga estoque, extrato e a própria nota fiscal."""
import json
from datetime import timedelta

import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from dever_api.core.db import utcnow
from dever_api.modules.merchants.models import Merchant
from dever_api.modules.messaging.models import OutboundMessage
from dever_api.modules.orders.models import Order
from dever_api.modules.orders.service import nfe_key_ok
from tests.test_api import API, CUSTOMER, admin, app, buy, client, new_product, set_profile, types  # noqa: F401


def make_key(cnpj: str = "12345678000195", number: int = 321) -> str:
    base = "35" + "2611" + cnpj + "55" + "001" + f"{number:09d}" + "1" + "12345678"
    assert len(base) == 43
    w, t = 2, 0
    for ch in reversed(base):
        t += int(ch) * w
        w = 2 if w == 9 else w + 1
    r = t % 11
    return base + str(0 if r in (0, 1) else 11 - r)


def create_partner(admin, **kw):
    body = {"store_name": "Moda Centro", "owner_name": "Carla Lima", "email": "carla@modacentro.test", "plan": "commission", "online_percent": 30, "commission_percent": 10, **kw}
    r = admin.post(f"{API}/admin/partners", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def partner_client(app, login):
    c = TestClient(app)
    r = c.post(f"{API}/auth/login", json={"email": login["email"], "password": login["password"]})
    assert r.status_code == 200, r.text
    return c


def partner_product(pc, qty=10, price=10000):
    r = pc.post(f"{API}/admin/products", json={"name": "Vestido floral", "type_id": types(pc)["ROU"], "price_cents": price, "cost_cents": 4000, "category": "Vestidos", "variants": [{"option1": "M", "qty": qty}]})
    assert r.status_code == 200, r.text
    return r.json()


def checkout(client, lines, **cust):
    r = client.post(f"{API}/public/checkout", json={"lines": lines, "customer": {**CUSTOMER, **cust}})
    assert r.status_code == 200, r.text
    return r.json()["token"]


def setup_world(admin, app):
    made = create_partner(admin)
    pc = partner_client(app, made["login"])
    pp = partner_product(pc)
    own = new_product(admin, name="Camiseta da casa", price=5000, variants=[{"option1": "M", "qty": 4}])
    return made, pc, pp, own


def test_contrato_define_a_parte_do_estoque_e_a_comissao(admin, app):
    made, pc, pp, _ = setup_world(admin, app)
    d = made["partner"]
    assert d["plan"] == "commission" and d["commission_percent"] == 10 and d["online_percent"] == 30
    assert made["login"]["password"] and len(made["login"]["password"]) >= 10
    # 30% de 10 peças: 3 vão para o e-commerce, 7 ficam no balcão
    row = admin.get(f"{API}/admin/partners").json()["items"][0]
    assert row["online_pieces"] == 3 and row["products"] == 1


def test_vitrine_nao_mostra_de_qual_loja_vem_a_peca(admin, app, client):
    made, pc, pp, own = setup_world(admin, app)
    lst = client.get(f"{API}/public/products").json()
    names = {i["name"] for i in lst["items"]}
    assert {"Vestido floral", "Camiseta da casa"} <= names
    raw = json.dumps(lst) + json.dumps(client.get(f"{API}/public/products/{pp['id']}").json())
    assert "merchant" not in raw and "moda-centro" not in raw.lower() and "Moda Centro" not in raw
    store = json.dumps(client.get(f"{API}/public/store").json())
    assert "Moda Centro" not in store


def test_peca_de_parceiro_sem_estoque_online_nao_aparece(admin, app, client):
    made = create_partner(admin, plan="subscription", monthly_fee_cents=4900, online_percent=0, commission_percent=0)
    assert made["partner"]["plan"] == "subscription" and made["partner"]["online_mode"] == "none"
    pc = partner_client(app, made["login"])
    partner_product(pc)
    assert "Vestido floral" not in {i["name"] for i in client.get(f"{API}/public/products").json()["items"]}


def test_frete_e_cobrado_uma_vez_com_as_regras_da_cidade_loja(admin, app, client):
    made, pc, pp, own = setup_world(admin, app)
    set_profile(admin, delivery_fee_cents=800)
    # o parceiro tem um frete diferente no cadastro dele: tem que ser ignorado
    pc.put(f"{API}/admin/profile", json={"delivery_fee_cents": 5000, "delivery_city_only": True, "city": "Outra Cidade"})
    pv = pp["variants"][0]["id"]
    ov = own["variants"][0]["id"]
    token = checkout(client, [{"variant_id": pv, "qty": 1}, {"variant_id": ov, "qty": 1}])
    t = client.get(f"{API}/public/orders/{token}").json()
    assert t["shipping_cents"] == 800 and t["subtotal_cents"] == 15000 and t["total_cents"] == 15800
    assert sorted(o["shipping_cents"] for o in t["orders"]) == [0, 800]
    nos = [o["order_no"] for o in t["orders"]]
    assert len(set(nos)) == 2  # números diferentes na plataforma toda


def test_so_partner_com_peca_no_carrinho_paga_o_frete_da_cidade_loja(admin, app, client):
    made, pc, pp, own = setup_world(admin, app)
    set_profile(admin, delivery_fee_cents=800)
    token = checkout(client, [{"variant_id": pp["variants"][0]["id"], "qty": 1}])
    t = client.get(f"{API}/public/orders/{token}").json()
    assert t["shipping_cents"] == 800 and t["total_cents"] == 10800 and t["orders"][0]["shipping_cents"] == 0
    oid = t["orders"][0]["id"]
    o = admin.get(f"{API}/admin/orders/{oid}").json()
    assert o["is_partner"] and o["platform_fee_cents"] == 1000 and o["merchant_net_cents"] == 9000  # comissão só sobre as peças


def test_parceiro_nao_ve_clientes_pedidos_nem_entregas(admin, app, client):
    made, pc, pp, own = setup_world(admin, app)
    checkout(client, [{"variant_id": pp["variants"][0]["id"], "qty": 1}], name="Maria Souza")
    for path in ("/admin/orders", "/admin/deliveries", "/admin/customers", "/admin/pickups", "/admin/whatsapp", "/admin/partners"):
        assert pc.get(f"{API}{path}").status_code == 403, path
    assert pc.get(f"{API}/admin/statement").status_code == 200
    raw = pc.get(f"{API}/admin/statement").text
    assert "Maria" not in raw and "9999" not in raw
    assert admin.get(f"{API}/admin/statement").status_code == 403  # a Cidade Loja usa a tela Parceiros


def test_mensagem_de_compra_e_aceite_ficam_com_a_cidade_loja(admin, app, client):
    made, pc, pp, own = setup_world(admin, app)
    checkout(client, [{"variant_id": pp["variants"][0]["id"], "qty": 1}], marketing_opt_in=True)
    with Session(app.state.engine) as s:
        owner = s.scalar(sa.select(Merchant.id).where(Merchant.is_platform_owner.is_(True)))
        msgs = list(s.scalars(sa.select(OutboundMessage)))
        assert msgs and all(m.merchant_id == owner for m in msgs)
    assert pc.get(f"{API}/admin/whatsapp/contacts").status_code == 403


def pay_and_deliver(admin, oid, pick=True):
    assert admin.post(f"{API}/admin/orders/{oid}/confirm-payment").status_code == 200
    assert admin.post(f"{API}/admin/orders/{oid}/advance").status_code == 200  # separando
    if pick:
        assert admin.post(f"{API}/admin/orders/{oid}/picked-up").status_code == 200
    r = admin.post(f"{API}/admin/orders/{oid}/advance")
    return r


def test_retirada_na_loja_parceira_e_obrigatoria_antes_de_sair_para_entrega(admin, app, client):
    made, pc, pp, own = setup_world(admin, app)
    token = checkout(client, [{"variant_id": pp["variants"][0]["id"], "qty": 2}], name="Maria Souza")
    oid = client.get(f"{API}/public/orders/{token}").json()["orders"][0]["id"]
    assert admin.get(f"{API}/admin/pickups").json()["orders"] == 0  # ainda não pago
    admin.post(f"{API}/admin/orders/{oid}/confirm-payment")
    pk = admin.get(f"{API}/admin/pickups").json()
    assert pk["orders"] == 1 and pk["pieces"] == 2 and pk["stores"][0]["name"] == "Moda Centro"
    assert "Maria" not in json.dumps(pk)  # a lista de retirada não tem dados do cliente
    admin.post(f"{API}/admin/orders/{oid}/advance")  # separando
    r = admin.post(f"{API}/admin/orders/{oid}/advance")
    assert r.status_code == 409 and "retire" in r.json()["detail"].lower()
    assert admin.post(f"{API}/admin/orders/{oid}/picked-up").status_code == 200
    assert admin.get(f"{API}/admin/pickups").json()["orders"] == 0
    assert admin.post(f"{API}/admin/orders/{oid}/advance").json()["status"] == "a_caminho"
    # pedido da própria Cidade Loja não tem o que retirar
    own_t = checkout(client, [{"variant_id": own["variants"][0]["id"], "qty": 1}])
    own_id = client.get(f"{API}/public/orders/{own_t}").json()["orders"][0]["id"]
    admin.post(f"{API}/admin/orders/{own_id}/confirm-payment")
    assert admin.post(f"{API}/admin/orders/{own_id}/picked-up").status_code == 409


def test_extrato_libera_depois_de_7_dias_e_repasse_so_uma_vez(admin, app, client):
    made, pc, pp, own = setup_world(admin, app)
    pid = made["partner"]["id"]
    token = checkout(client, [{"variant_id": pp["variants"][0]["id"], "qty": 1}])
    oid = client.get(f"{API}/public/orders/{token}").json()["orders"][0]["id"]
    pay_and_deliver(admin, oid)
    assert admin.post(f"{API}/admin/orders/{oid}/advance").json()["status"] == "entregue"
    st = pc.get(f"{API}/admin/statement").json()
    line = st["lines"][0]
    assert line["gross_cents"] == 10000 and line["fee_cents"] == 1000 and line["net_cents"] == 9000 and line["state"] == "andamento"
    assert st["totals"]["in_progress_cents"] == 9000 and st["totals"]["released_cents"] == 0
    r = admin.post(f"{API}/admin/partners/{pid}/payout", json={"reference": "Pix 123"})
    assert r.status_code == 409  # ainda no prazo de arrependimento
    with Session(app.state.engine) as s:
        o = s.get(Order, oid)
        o.delivered_at = utcnow() - timedelta(days=8)
        s.commit()
    st = pc.get(f"{API}/admin/statement").json()
    assert st["lines"][0]["state"] == "liberado" and st["totals"]["released_cents"] == 9000
    r = admin.post(f"{API}/admin/partners/{pid}/payout", json={"reference": "Pix 123"})
    assert r.status_code == 200 and r.json()["payout"]["amount_cents"] == 9000
    st = pc.get(f"{API}/admin/statement").json()
    assert st["lines"][0]["state"] == "repassado" and st["totals"]["paid_out_cents"] == 9000 and st["payouts"][0]["reference"] == "Pix 123"
    assert admin.post(f"{API}/admin/partners/{pid}/payout", json={}).status_code == 409


def test_nota_fiscal_chave_valida_e_do_cnpj_certo(admin, app, client):
    assert nfe_key_ok(make_key()) and not nfe_key_ok(make_key()[:-1] + "0" if make_key()[-1] != "0" else make_key()[:-1] + "1")
    made, pc, pp, own = setup_world(admin, app)
    pc.put(f"{API}/admin/profile", json={"seller_doc": "12.345.678/0001-95", "seller_name": "Moda Centro Ltda"})
    token = checkout(client, [{"variant_id": pp["variants"][0]["id"], "qty": 1}])
    t = client.get(f"{API}/public/orders/{token}").json()
    oid = t["orders"][0]["id"]
    assert pc.put(f"{API}/admin/orders/{oid}/invoice", json={"key": make_key()}).status_code == 409  # ainda não pago
    admin.post(f"{API}/admin/orders/{oid}/confirm-payment")
    bad = make_key()
    bad = bad[:-1] + str((int(bad[-1]) + 1) % 10)
    assert pc.put(f"{API}/admin/orders/{oid}/invoice", json={"key": bad}).status_code == 422
    assert pc.put(f"{API}/admin/orders/{oid}/invoice", json={"key": make_key("99999999000191")}).status_code == 422  # CNPJ de outra loja
    r = pc.put(f"{API}/admin/orders/{oid}/invoice", json={"key": make_key(number=321)})
    assert r.status_code == 200 and r.json()["invoice_number"] == "321"
    inv = client.get(f"{API}/public/orders/{token}").json()["orders"][0]["invoice"]
    assert inv["number"] == "321" and inv["key"] == make_key(number=321)
    st = pc.get(f"{API}/admin/statement").json()
    assert st["lines"][0]["invoice"]["number"] == "321" and not st["lines"][0]["invoice_pending"]
    # nota de uma loja não vai para o pedido de outra
    other = create_partner(admin, store_name="Outra Loja", email="outro@loja.test")
    oc = partner_client(app, other["login"])
    assert oc.put(f"{API}/admin/orders/{oid}/invoice", json={"number": "5"}).status_code == 404


def test_comprador_so_aparece_ao_parceiro_se_a_cidade_loja_liberar(admin, app, client):
    made, pc, pp, own = setup_world(admin, app)
    token = checkout(client, [{"variant_id": pp["variants"][0]["id"], "qty": 1}], name="Maria Souza")
    oid = client.get(f"{API}/public/orders/{token}").json()["orders"][0]["id"]
    admin.post(f"{API}/admin/orders/{oid}/confirm-payment")
    assert "buyer" not in pc.get(f"{API}/admin/statement").json()["lines"][0]
    assert admin.patch(f"{API}/admin/partners/{made['partner']['id']}", json={"share_buyer_for_invoice": True}).status_code == 200
    b = pc.get(f"{API}/admin/statement").json()["lines"][0]["buyer"]
    assert b["name"] == "Maria Souza" and b["cep"] == "18000000" and "phone" not in json.dumps(b) and "99999" not in json.dumps(b)


def test_loja_pausada_some_da_vitrine_e_perde_o_acesso(admin, app, client):
    made, pc, pp, own = setup_world(admin, app)
    assert admin.patch(f"{API}/admin/partners/{made['partner']['id']}", json={"status": "suspended"}).status_code == 200
    assert pc.get(f"{API}/admin/products").status_code == 403
    assert "Vestido floral" not in {i["name"] for i in client.get(f"{API}/public/products").json()["items"]}


def test_contrato_com_comissao_exige_porcentagens(admin):
    r = admin.post(f"{API}/admin/partners", json={"store_name": "Loja X", "owner_name": "Dona X", "email": "x@loja.test", "plan": "commission", "online_percent": 0, "commission_percent": 0})
    assert r.status_code == 422
    r = admin.post(f"{API}/admin/partners", json={"store_name": "Loja X", "owner_name": "Dona X", "email": "email-ruim", "plan": "subscription"})
    assert r.status_code == 422


def test_trocar_plano_e_nova_senha(admin, app):
    made = create_partner(admin)
    pid = made["partner"]["id"]
    r = admin.patch(f"{API}/admin/partners/{pid}", json={"plan": "subscription", "monthly_fee_cents": 4900, "billing_status": "overdue"})
    assert r.status_code == 200
    d = r.json()
    assert d["plan"] == "subscription" and d["monthly_fee_cents"] == 4900 and d["online_mode"] == "none" and d["commission_percent"] == 0 and d["billing_status"] == "overdue"
    pw = admin.post(f"{API}/admin/partners/{pid}/new-password").json()
    c = TestClient(app)
    assert c.post(f"{API}/auth/login", json={"email": pw["email"], "password": made["login"]["password"]}).status_code == 401
    assert c.post(f"{API}/auth/login", json={"email": pw["email"], "password": pw["password"]}).status_code == 200


def test_trocar_a_propria_senha(admin, app):
    made = create_partner(admin)
    pc = partner_client(app, made["login"])
    assert pc.put(f"{API}/auth/password", json={"current": "errada", "new": "senha-nova-123"}).status_code == 422
    assert pc.put(f"{API}/auth/password", json={"current": made["login"]["password"], "new": "curta"}).status_code == 422
    assert pc.put(f"{API}/auth/password", json={"current": made["login"]["password"], "new": "senha-nova-123"}).status_code == 200
    c = TestClient(app)
    assert c.post(f"{API}/auth/login", json={"email": made["login"]["email"], "password": made["login"]["password"]}).status_code == 401
    assert c.post(f"{API}/auth/login", json={"email": made["login"]["email"], "password": "senha-nova-123"}).status_code == 200
