"""Testes da API de ponta a ponta: a loja é criada, o cliente compra, a loja confirma e entrega."""
import io
import os
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

import dever_api.models  # noqa: F401
from dever_api.core.db import Base, make_engine, utcnow
from dever_api.main import create_app
from dever_api.modules.merchants import service as merchants
from dever_api.modules.merchants.models import Membership, User
from dever_api.core.security import hash_password

API = "/api/v1"
CEP_OK = {"street": "Rua das Flores", "neighborhood": "Centro", "city": "Sorocaba", "uf": "SP"}
PIX_CPF = "52998224725"  # CPF de teste válido (usado só como chave Pix de exemplo)


@pytest.fixture()
def app(tmp_path):
    url = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'api.db'}"
    app = create_app(database_url=url, media_dir=tmp_path / "media", session_secret="teste", run_jobs=False)
    Base.metadata.drop_all(app.state.engine)
    Base.metadata.create_all(app.state.engine)
    app.state.cep_lookup = lambda cep: dict(CEP_OK) if cep != "00000000" else False
    with Session(app.state.engine) as s:
        merchants.bootstrap(s, email="dono@dever.test", password="senha-de-teste-1", name="Felipe", store_name="Dever")
        s.commit()
    yield app
    Base.metadata.drop_all(app.state.engine)
    app.state.engine.dispose()


@pytest.fixture()
def client(app):
    return TestClient(app)


@pytest.fixture()
def admin(app):
    c = TestClient(app)
    r = c.post(f"{API}/auth/login", json={"email": "dono@dever.test", "password": "senha-de-teste-1"})
    assert r.status_code == 200, r.text
    return c


def types(admin):
    return {t["code"]: t["id"] for t in admin.get(f"{API}/admin/product-types").json()["items"]}


def new_product(admin, name="Camiseta básica", price=7990, cost=3200, variants=None, **extra):
    variants = variants if variants is not None else [{"option1": "P", "qty": 3}, {"option1": "M", "qty": 5}]
    r = admin.post(f"{API}/admin/products", json={"name": name, "type_id": types(admin)["ROU"], "price_cents": price, "cost_cents": cost, "category": "Camisetas", "variants": variants, **extra})
    assert r.status_code == 200, r.text
    return r.json()


def set_profile(admin, **kw):
    r = admin.put(f"{API}/admin/profile", json=kw)
    assert r.status_code == 200, r.text
    return r.json()


CUSTOMER = {"name": "Maria Souza", "phone": "(15) 99999-1234", "delivery": "entrega", "cep": "18000-000", "street": "Rua das Flores", "number": "120", "neighborhood": "Centro", "complement": ""}


def buy(client, variant_id, qty=1, **cust):
    return client.post(f"{API}/public/checkout", json={"lines": [{"variant_id": variant_id, "qty": qty}], "customer": {**CUSTOMER, **cust}})


# ------------------------------------------------------------------ acesso
def test_painel_exige_login_e_senha_errada_e_recusada(client):
    assert client.get(f"{API}/admin/products").status_code == 401
    r = client.post(f"{API}/auth/login", json={"email": "dono@dever.test", "password": "errada"})
    assert r.status_code == 401 and "incorretos" in r.json()["detail"]


def test_login_cria_sessao_e_me_mostra_a_loja(admin):
    me = admin.get(f"{API}/auth/me").json()
    assert me["email"] == "dono@dever.test" and me["merchant"]["slug"] == "dever"
    admin.post(f"{API}/auth/logout")
    assert admin.get(f"{API}/auth/me").status_code == 401


def test_tentativas_demais_de_login_sao_bloqueadas(client):
    from dever_api.modules.merchants import router

    router._attempts.clear()
    codes = [client.post(f"{API}/auth/login", json={"email": "x@y.test", "password": "a"}).status_code for _ in range(10)]
    router._attempts.clear()
    assert codes[:8] == [401] * 8 and codes[-1] == 429


# ------------------------------------------------------------------ perfil
def test_perfil_valida_whatsapp_pix_e_documento(admin):
    assert admin.put(f"{API}/admin/profile", json={"whatsapp": "123"}).status_code == 422
    assert admin.put(f"{API}/admin/profile", json={"seller_doc": "11111111111"}).status_code == 422
    assert admin.put(f"{API}/admin/profile", json={"public_url": "rua das flores 10"}).status_code == 422
    p = set_profile(admin, whatsapp="(15) 99999-1234", pix_key=PIX_CPF, pix_name="felipe souza", seller_name="Felipe Souza", seller_doc="529.982.247-25", seller_email="contato@dever.com.br", public_url="dever.com.br", accent="#ff0000")
    assert p["whatsapp"] == "5515999991234" and p["pix_key_type"] == "cpf" and p["pix_name"] == "Felipe Souza"
    assert p["seller"]["doc_formatted"] == "529.982.247-25" and p["public_url"] == "https://dever.com.br"
    assert set_profile(admin, accent="vermelho")["accent"] == "#111111"


def test_perfil_publico_nao_vaza_a_chave_pix(admin, client):
    set_profile(admin, pix_key=PIX_CPF)
    pub = client.get(f"{API}/public/store").json()
    assert "pix_key" not in pub and pub["slug"] == "dever"


# ------------------------------------------------------------------ catálogo
def test_produto_nasce_com_codigo_sku_e_estoque_no_online(admin, client):
    p = new_product(admin)
    assert p["code"] == "ROU-0001" and [v["sku"] for v in p["variants"]] == ["ROU-0001-P", "ROU-0001-M"]
    assert p["stock"]["total"] == 8 and p["stock"]["online"] == 8  # regra padrão da loja da plataforma: tudo para o online
    assert new_product(admin, "Outra camiseta")["code"] == "ROU-0002"
    pub = client.get(f"{API}/public/products").json()
    assert len(pub["items"]) == 2 and pub["facets"]["sizes"] == ["P", "M"]
    d = client.get(f"{API}/public/products/{p['id']}").json()
    assert d["available"] == 8 and [v["available"] for v in d["variants"]] == [3, 5]


def test_vitrine_ordena_e_filtra(admin, client):
    a = new_product(admin, "Camiseta cara", price=20000, variants=[{"option1": "G", "qty": 4}])
    b = new_product(admin, "Camiseta barata", price=5000, variants=[{"option1": "P", "qty": 4}])
    c = new_product(admin, "Camiseta esgotada", price=1000, variants=[{"option1": "M", "qty": 0}])
    names = lambda **q: [i["name"] for i in client.get(f"{API}/public/products", params=q).json()["items"]]
    assert names(sort="menor") == ["Camiseta barata", "Camiseta cara", "Camiseta esgotada"]
    assert names(sort="maior")[0] == "Camiseta cara" and names(sort="maior")[-1] == "Camiseta esgotada"
    assert names(size="G") == ["Camiseta cara"] and names(q="barata") == ["Camiseta barata"]
    assert client.get(f"{API}/public/products/{c['id']}").json()["badge"] == "Esgotado"


def test_produto_inativo_ou_oculto_some_da_vitrine(admin, client):
    p = new_product(admin)
    assert admin.patch(f"{API}/admin/products/{p['id']}", json={"published_online": False}).status_code == 200
    assert client.get(f"{API}/public/products").json()["items"] == []
    assert client.get(f"{API}/public/products/{p['id']}").status_code == 404


def test_opcoes_repetidas_e_codigo_de_barras_invalido_sao_recusados(admin):
    r = admin.post(f"{API}/admin/products", json={"name": "Teste", "type_id": types(admin)["ROU"], "price_cents": 100, "variants": [{"option1": "P"}, {"option1": "p"}]})
    assert r.status_code == 422 and "repetidas" in r.json()["detail"]
    p = new_product(admin)
    assert admin.post(f"{API}/admin/products/{p['id']}/variants", json={"option1": "G", "barcode": "123"}).status_code == 422
    ok = admin.post(f"{API}/admin/products/{p['id']}/variants", json={"option1": "G", "qty": 2, "barcode": "7891234567895"})
    assert ok.status_code == 200 and ok.json()["stock"]["total"] == 10
    assert admin.post(f"{API}/admin/products/{p['id']}/variants", json={"option1": "G"}).status_code == 409


def test_foto_do_produto_sobe_vira_principal_e_pode_ser_apagada(admin, client):
    p = new_product(admin)

    def jpeg(color):
        buf = io.BytesIO()
        Image.new("RGB", (900, 1100), color).save(buf, "JPEG")
        return buf.getvalue()

    one = admin.post(f"{API}/admin/products/{p['id']}/photos", files={"file": ("a.jpg", jpeg("red"), "image/jpeg")}).json()
    two = admin.post(f"{API}/admin/products/{p['id']}/photos", files={"file": ("b.jpg", jpeg("blue"), "image/jpeg")}).json()
    assert len(two["photos"]) == 2 and two["photo"] == one["photo"]
    second = two["photos"][1]["id"]
    assert admin.post(f"{API}/admin/photos/{second}/main").json()["photos"][0]["id"] == second
    assert client.get(client_url := client.get(f"{API}/public/products").json()["items"][0]["photo"]).status_code == 200
    assert admin.post(f"{API}/admin/products/{p['id']}/photos", files={"file": ("x.txt", b"nao e foto", "text/plain")}).status_code == 422
    assert len(admin.delete(f"{API}/admin/photos/{second}").json()["photos"]) == 1


def test_uma_loja_nao_enxerga_o_produto_da_outra(app, admin):
    p = new_product(admin)
    with Session(app.state.engine) as s:
        m2 = merchants.create_merchant(s, store_name="Loja Parceira")
        u = User(email="outra@loja.test", name="Outra", password_hash=hash_password("outra-senha-123"))
        s.add(u)
        s.flush()
        s.add(Membership(user_id=u.id, merchant_id=m2.id, role="owner"))
        s.commit()
    other = TestClient(app)
    assert other.post(f"{API}/auth/login", json={"email": "outra@loja.test", "password": "outra-senha-123"}).status_code == 200
    assert other.get(f"{API}/admin/products").json()["total"] == 0
    assert other.get(f"{API}/admin/products/{p['id']}").status_code == 404
    assert other.patch(f"{API}/admin/products/{p['id']}", json={"name": "Invadido"}).status_code == 404
    assert other.post(f"{API}/admin/stock/receive", json={"variant_id": p["variants"][0]["id"], "qty": 5}).status_code == 404


# ------------------------------------------------------------------ estoque
def test_entrada_respeita_a_regra_de_porcentagem(admin):
    p = new_product(admin, variants=[{"option1": "U", "qty": 0}])
    vid = p["variants"][0]["id"]
    r = admin.put(f"{API}/admin/stock/allocation/online", json={"mode": "percent", "percent": 30})
    assert r.status_code == 200
    out = admin.post(f"{API}/admin/stock/receive", json={"variant_id": vid, "qty": 10, "unit_cost_cents": 2500}).json()
    assert out["shares"] == {"online": 3, "store": 7} and out["total"] == 10
    got = admin.get(f"{API}/admin/products/{p['id']}").json()
    assert got["stock"] == {"total": 10, "store": 7, "online": 3, "reserved": 0} and got["cost_cents"] == 2500
    assert admin.get(f"{API}/admin/stock/reconcile").json()["ok"] is True


def test_mudar_a_regra_e_redistribuir_o_que_ja_existe(admin):
    p = new_product(admin, variants=[{"option1": "U", "qty": 10}])  # tudo online
    r = admin.put(f"{API}/admin/stock/allocation/online", json={"mode": "percent", "percent": 40, "apply_to_existing": True}).json()
    assert r["moved"] == 6
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"] == {"total": 10, "store": 6, "online": 4, "reserved": 0}
    assert admin.put(f"{API}/admin/stock/allocation/online", json={"mode": "percent", "percent": 0}).status_code == 422


def test_excecao_por_peca_vale_mais_que_a_regra_da_loja(admin):
    p = new_product(admin, variants=[{"option1": "U", "qty": 0}])
    vid = p["variants"][0]["id"]
    admin.put(f"{API}/admin/stock/allocation/online", json={"mode": "percent", "percent": 50})
    admin.put(f"{API}/admin/stock/allocation/online/variants/{vid}", json={"mode": "percent", "percent": 10})
    assert admin.post(f"{API}/admin/stock/receive", json={"variant_id": vid, "qty": 10}).json()["shares"]["online"] == 1
    assert admin.get(f"{API}/admin/stock/allocation").json()["channels"][0]["overrides"][0]["percent"] == 10
    admin.delete(f"{API}/admin/stock/allocation/online/variants/{vid}")
    assert admin.post(f"{API}/admin/stock/receive", json={"variant_id": vid, "qty": 10}).json()["shares"]["online"] == 5


def test_ajuste_nao_deixa_o_estoque_negativo(admin):
    p = new_product(admin, variants=[{"option1": "U", "qty": 2}])
    vid = p["variants"][0]["id"]
    assert admin.post(f"{API}/admin/stock/adjust", json={"variant_id": vid, "channel": "online", "delta": -5}).status_code == 409
    assert admin.post(f"{API}/admin/stock/adjust", json={"variant_id": vid, "channel": "online", "delta": -1, "reason": "damage", "note": "rasgou"}).status_code == 200
    mv = admin.get(f"{API}/admin/stock/movements", params={"variant_id": vid}).json()["items"]
    assert mv[0]["delta"] == -1 and mv[0]["reason"] == "damage"


# ------------------------------------------------------------------ balcão
def test_venda_no_balcao_busca_a_peca_no_online_e_pode_ser_devolvida(admin):
    p = new_product(admin, variants=[{"option1": "U", "qty": 3}])  # tudo online, balcão vazio
    vid = p["variants"][0]["id"]
    sale = admin.post(f"{API}/admin/sales/counter", json={"lines": [{"variant_id": vid, "qty": 2, "unit_price_cents": 7000}]})
    assert sale.status_code == 200, sale.text
    body = sale.json()
    assert body["total_cents"] == 14000
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"]["total"] == 1
    assert admin.post(f"{API}/admin/sales/counter", json={"lines": [{"variant_id": vid, "qty": 5}]}).status_code == 409
    mid = body["lines"][0]["movement_id"]
    assert admin.post(f"{API}/admin/sales/counter/{mid}/refund").status_code == 200
    assert admin.post(f"{API}/admin/sales/counter/{mid}/refund").status_code == 409
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"]["total"] == 3
    assert admin.get(f"{API}/admin/stock/reconcile").json()["ok"] is True


def test_painel_soma_vendas_e_lucro_e_exporta_csv(admin):
    p = new_product(admin, price=10000, cost=4000, variants=[{"option1": "U", "qty": 10}])
    vid = p["variants"][0]["id"]
    admin.post(f"{API}/admin/sales/counter", json={"lines": [{"variant_id": vid, "qty": 2}]})
    d = admin.get(f"{API}/admin/dashboard").json()
    assert d["revenue_cents"] == 20000 and d["profit_cents"] == 12000 and d["units"] == 2 and d["margin_pct"] == 60
    assert d["kpi"]["pieces"] == 8 and d["channels"][0]["name"] == "Loja física"
    csv = admin.get(f"{API}/admin/export/sales.csv")
    assert csv.status_code == 200 and "Camiseta básica" in csv.text and csv.text.startswith("﻿Data;")
    st = admin.get(f"{API}/admin/export/stock.csv").text
    assert "ROU-0001-U" in st and ";" in st


def test_checklist_avanca_conforme_a_loja_se_configura(admin):
    cl = admin.get(f"{API}/admin/checklist").json()
    assert cl["done"] == 0 and cl["total"] == 8
    set_profile(admin, store_name="Dever Roupas", whatsapp="15999991234", pix_key=PIX_CPF)
    assert admin.get(f"{API}/admin/checklist").json()["done"] == 2


def test_dados_de_exemplo_entram_e_saem(admin, client):
    assert admin.post(f"{API}/admin/demo").json()["created"] == 12
    assert admin.post(f"{API}/admin/demo").json()["created"] == 0
    assert admin.get(f"{API}/admin/stock/reconcile").json()["ok"] is True
    assert len(client.get(f"{API}/public/products").json()["items"]) == 12
    assert admin.get(f"{API}/admin/dashboard").json()["units"] > 0
    assert admin.delete(f"{API}/admin/demo").json()["removed"] == 12
    assert client.get(f"{API}/public/products").json()["items"] == []


# ------------------------------------------------------------------ compra completa
def test_compra_completa_do_carrinho_ate_a_entrega(admin, client):
    set_profile(admin, pix_key=PIX_CPF, pix_name="Dever", city="Sorocaba", delivery_fee_cents=1500, whatsapp="15999991234")
    p = new_product(admin, variants=[{"option1": "M", "qty": 5}])
    vid = p["variants"][0]["id"]

    chk = client.post(f"{API}/public/cart/check", json={"lines": [{"variant_id": vid, "qty": 2}]}).json()
    assert chk["ok"] and chk["subtotal_cents"] == 15980

    r = buy(client, vid, 2)
    assert r.status_code == 200, r.text
    token = r.json()["token"]
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"] == {"total": 5, "store": 0, "online": 5, "reserved": 2}

    t = client.get(f"{API}/public/orders/{token}").json()
    o = t["orders"][0]
    assert t["total_cents"] == 15980 + 1500 and o["status"] == "aguardando_pagamento" and o["order_no"] == 1
    assert t["pix"]["code"].startswith("000201") and "<svg" in t["pix"]["qr_svg"] and t["address"]["city"] == "Sorocaba"
    assert o["items"][0]["qty"] == 2 and o["can_return"] is False

    assert client.post(f"{API}/public/orders/{token}/paid").status_code == 200
    assert client.get(f"{API}/public/orders/{token}").json()["orders"][0]["paid_reported"] is True
    lst = admin.get(f"{API}/admin/orders").json()
    assert lst["items"][0]["paid_reported"] is True and lst["counts"]["aguardando_pagamento"] == 1

    oid = o["id"]
    paid = admin.post(f"{API}/admin/orders/{oid}/confirm-payment").json()
    assert paid["status"] == "pago" and paid["next_label"] == "Começar a separar"
    assert admin.post(f"{API}/admin/orders/{oid}/confirm-payment").status_code == 409
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"] == {"total": 3, "store": 0, "online": 3, "reserved": 0}

    assert admin.put(f"{API}/admin/orders/{oid}/delivery", json={"courier": "Carlos Moto", "eta_date": "2026-12-01", "eta_period": "tarde", "note": "Chegamos entre 14h e 18h"}).json()["eta"] == "terça, 01/12, à tarde"
    assert admin.post(f"{API}/admin/orders/{oid}/advance").json()["status"] == "separando"
    assert admin.post(f"{API}/admin/orders/{oid}/advance").json()["status"] == "a_caminho"
    assert admin.post(f"{API}/admin/orders/{oid}/advance").json()["status"] == "entregue"
    assert admin.post(f"{API}/admin/orders/{oid}/advance").status_code == 409

    done = client.get(f"{API}/public/orders/{token}").json()["orders"][0]
    assert done["can_return"] is True and "Quem entrega: Carlos" in " ".join(e["note"] for e in done["events"])
    ret = client.post(f"{API}/public/orders/{token}/return", json={"reason": "Não serviu"})
    assert ret.status_code == 200
    assert client.post(f"{API}/public/orders/{token}/return", json={}).status_code == 409

    rows = admin.get(f"{API}/admin/sales").json()
    assert rows["revenue_cents"] == 15980 and rows["items"][0]["channel"] == "online"
    back = admin.post(f"{API}/admin/orders/{oid}/cancel", json={"note": "Devolução aceita"}).json()
    assert back["status"] == "devolvido" and back["return_status"] == "refunded"
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"]["total"] == 5
    assert admin.get(f"{API}/admin/sales").json()["revenue_cents"] == 0
    assert admin.get(f"{API}/admin/stock/reconcile").json()["ok"] is True
    assert admin.get(f"{API}/admin/orders", params={"status": "encerrados"}).json()["items"][0]["status"] == "devolvido"


def test_nao_vende_mais_do_que_tem(admin, client):
    p = new_product(admin, variants=[{"option1": "M", "qty": 2}])
    vid = p["variants"][0]["id"]
    r = buy(client, vid, 3)
    assert r.status_code == 409 and "só restam 2" in r.json()["detail"]
    assert buy(client, vid, 2).status_code == 200
    r2 = buy(client, vid, 1)
    assert r2.status_code == 409 and "acabou" in r2.json()["detail"]
    chk = client.post(f"{API}/public/cart/check", json={"lines": [{"variant_id": vid, "qty": 1}]}).json()
    assert chk["ok"] is False and chk["lines"][0]["problem"] == "Esse produto acabou."


def test_cancelar_pedido_nao_pago_devolve_a_peca(admin, client):
    p = new_product(admin, variants=[{"option1": "M", "qty": 2}])
    vid = p["variants"][0]["id"]
    token = buy(client, vid, 2).json()["token"]
    oid = client.get(f"{API}/public/orders/{token}").json()["orders"][0]["id"]
    assert admin.post(f"{API}/admin/orders/{oid}/cancel", json={"note": "Cliente desistiu"}).json()["status"] == "cancelado"
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"]["reserved"] == 0
    assert admin.post(f"{API}/admin/orders/{oid}/cancel", json={}).status_code == 409
    assert buy(client, vid, 2).status_code == 200


def test_pedido_vencido_sem_pagamento_libera_as_pecas(admin, app, client):
    from dever_api.modules.orders import service as orders

    set_profile(admin, reserve_hours=2)
    p = new_product(admin, variants=[{"option1": "M", "qty": 2}])
    vid = p["variants"][0]["id"]
    ficou = buy(client, vid, 1).json()["token"]
    pagou = buy(client, vid, 1).json()["token"]
    client.post(f"{API}/public/orders/{pagou}/paid")  # avisou que pagou: a loja precisa conferir, não vence
    with Session(app.state.engine) as s:
        assert orders.expire_unpaid(s, utcnow() + timedelta(hours=1)) == 0
        assert orders.expire_unpaid(s, utcnow() + timedelta(hours=3)) == 1
        s.commit()
    assert client.get(f"{API}/public/orders/{ficou}").json()["orders"][0]["status"] == "cancelado"
    assert client.get(f"{API}/public/orders/{pagou}").json()["orders"][0]["status"] == "aguardando_pagamento"
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"]["reserved"] == 1


@pytest.mark.parametrize("mudanca,trecho", [
    ({"name": "Maria"}, "nome e sobrenome"),
    ({"phone": "123"}, "WhatsApp inválido"),
    ({"cep": "123"}, "8 números"),
    ({"cep": "00000000"}, "Não encontramos"),
    ({"street": ""}, "rua e bairro"),
    ({"number": "abc"}, "número da casa"),
    ({"delivery": "retirada"}, "retirada"),
])
def test_dados_do_cliente_sao_validados(admin, client, mudanca, trecho):
    p = new_product(admin, variants=[{"option1": "M", "qty": 5}])
    r = buy(client, p["variants"][0]["id"], 1, **mudanca)
    assert r.status_code == 422 and trecho in r.json()["detail"], r.text
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"]["reserved"] == 0


def test_loja_que_entrega_so_na_cidade_recusa_outro_cep(admin, client):
    set_profile(admin, city="Votorantim", delivery_city_only=True)
    p = new_product(admin, variants=[{"option1": "M", "qty": 5}])
    r = buy(client, p["variants"][0]["id"])
    assert r.status_code == 422 and "só em Votorantim" in r.json()["detail"]


def test_retirada_na_loja_so_quando_a_loja_aceita(admin, client):
    p = new_product(admin, variants=[{"option1": "M", "qty": 5}])
    vid = p["variants"][0]["id"]
    set_profile(admin, pickup_enabled=True, pickup_address="Rua A, 10")
    token = buy(client, vid, 1, delivery="retirada", cep="", street="", number="", neighborhood="").json()["token"]
    t = client.get(f"{API}/public/orders/{token}").json()
    assert t["shipping_cents"] == 0 and t["orders"][0]["steps"][3] == "pronto_retirada"


def test_pedido_inexistente_e_token_invalido(client):
    assert client.get(f"{API}/public/orders/naoexiste").status_code == 404
    assert client.post(f"{API}/public/orders/naoexiste/paid").status_code == 404


def test_comissao_e_repasse_ficam_gravados_no_pedido(admin, client, app):
    from dever_api.modules.merchants.models import MerchantChannel
    import sqlalchemy as sa

    p = new_product(admin, price=10000, variants=[{"option1": "M", "qty": 5}])
    with Session(app.state.engine) as s:
        mc = s.scalars(sa.select(MerchantChannel).where(MerchantChannel.channel_id == 2)).first()
        mc.commission_bps = 1000
        s.commit()
    token = buy(client, p["variants"][0]["id"], 1).json()["token"]
    oid = client.get(f"{API}/public/orders/{token}").json()["orders"][0]["id"]
    o = admin.get(f"{API}/admin/orders/{oid}").json()
    assert o["commission_bps"] == 1000 and o["platform_fee_cents"] == 1000 and o["merchant_net_cents"] == 9000


def test_quadro_de_entregas_agrupa_por_etapa(admin, client):
    p = new_product(admin, variants=[{"option1": "M", "qty": 9}])
    vid = p["variants"][0]["id"]
    ids = []
    for _ in range(3):
        tk = buy(client, vid).json()["token"]
        ids.append(client.get(f"{API}/public/orders/{tk}").json()["orders"][0]["id"])
    for i in ids[:2]:
        admin.post(f"{API}/admin/orders/{i}/confirm-payment")
    admin.post(f"{API}/admin/orders/{ids[1]}/advance")
    admin.post(f"{API}/admin/orders/{ids[1]}/advance")
    board = admin.get(f"{API}/admin/deliveries").json()
    cols = {c["key"]: [o["id"] for o in c["orders"]] for c in board["columns"]}
    assert cols == {"separar": [ids[0]], "rota": [ids[1]], "feito": []} and board["pending_payment"] == 1


def test_estado_do_pedido_muda_quando_algo_acontece(admin, client):
    p = new_product(admin, variants=[{"option1": "M", "qty": 5}])
    token = buy(client, p["variants"][0]["id"]).json()["token"]
    before = client.get(f"{API}/public/orders/{token}/state").json()["v"]
    oid = client.get(f"{API}/public/orders/{token}").json()["orders"][0]["id"]
    admin.post(f"{API}/admin/orders/{oid}/confirm-payment")
    assert client.get(f"{API}/public/orders/{token}/state").json()["v"] != before


# ------------------------------------------------------------------ relatório de ações em produtos
def test_relatorio_junta_estoque_e_cadastro_e_filtra(admin):
    from datetime import date as _d

    a = new_product(admin, name="Camiseta azul", category="Camisetas", variants=[{"option1": "U", "qty": 10}])
    b = new_product(admin, name="Calça preta", category="Calças", price=15000, variants=[{"option1": "40", "qty": 4}])
    admin.patch(f"{API}/admin/products/{a['id']}", json={"price_cents": 8990, "name": "Camiseta azul-marinho"})
    admin.patch(f"{API}/admin/products/{a['id']}", json={"price_cents": 8990})  # nada mudou: não registra
    admin.post(f"{API}/admin/sales/counter", json={"lines": [{"variant_id": a["variants"][0]["id"], "qty": 2}]})
    admin.post(f"{API}/admin/stock/adjust", json={"variant_id": b["variants"][0]["id"], "channel": "online", "delta": -1, "reason": "damage", "note": "rasgou"})

    r = admin.get(f"{API}/admin/reports/activity").json()
    acts = [x["action"] for x in r["items"]]
    assert acts.count("catalog.updated") == 1 and acts.count("catalog.created") == 2 and "stock.sale" in acts and "stock.damage" in acts and "stock.initial" in acts
    upd = next(x for x in r["items"] if x["action"] == "catalog.updated")
    assert "Preço: R$ 79,90 → R$ 89,90" in upd["detail"] and upd["user"] == "Felipe"
    assert r["total"] == len(r["items"]) and r["summary"]["sold_units"] == 2 and r["summary"]["sold_cents"] == 2 * 8990

    assert "stock.rebalance" not in acts and "stock.reallocation" not in acts  # o vai e vem automático entre canais não polui a lista
    admin.post(f"{API}/admin/stock/reallocate", json={"variant_id": b["variants"][0]["id"], "from_channel": "online", "to_channel": "store", "qty": 2})
    manual = admin.get(f"{API}/admin/reports/activity", params={"action": ["stock.reallocation"]}).json()
    assert manual["total"] == 2 and manual["summary"]["pieces_in"] == 0
    assert admin.get(f"{API}/admin/reports/activity", params={"action": ["stock.rebalance"]}).json()["total"] >= 2  # a venda no balcão puxou peça do online

    only_sales = admin.get(f"{API}/admin/reports/activity", params={"action": ["stock.sale"]}).json()
    assert [x["action"] for x in only_sales["items"]] == ["stock.sale"] and only_sales["items"][0]["value_cents"] == 17980
    assert {x["product"] for x in admin.get(f"{API}/admin/reports/activity", params={"category": "Calças"}).json()["items"]} == {"Calça preta"}
    assert {x["product"] for x in admin.get(f"{API}/admin/reports/activity", params={"q": "marinho"}).json()["items"]} == {"Camiseta azul-marinho"}
    assert admin.get(f"{API}/admin/reports/activity", params={"product_id": b["id"], "action": ["stock.damage", "catalog.created"]}).json()["total"] == 2
    assert all(x["channel"] == "online" for x in admin.get(f"{API}/admin/reports/activity", params={"channel": "online"}).json()["items"])
    assert {x["kind"] for x in admin.get(f"{API}/admin/reports/activity", params={"channel": "store"}).json()["items"]} == {"stock"}  # cadastro não tem canal
    amanha = _d.today().replace(year=_d.today().year + 1).isoformat()
    assert admin.get(f"{API}/admin/reports/activity", params={"date_from": amanha}).json()["total"] == 0
    hoje = _d.today().isoformat()
    assert admin.get(f"{API}/admin/reports/activity", params={"date_from": hoje, "date_to": hoje}).json()["total"] >= 1
    assert admin.get(f"{API}/admin/reports/activity", params={"date_from": "ontem"}).status_code == 422
    p1 = admin.get(f"{API}/admin/reports/activity", params={"limit": 2}).json()["items"]
    p2 = admin.get(f"{API}/admin/reports/activity", params={"limit": 2, "offset": 2}).json()["items"]
    assert len(p1) == 2 and {x["id"] for x in p1}.isdisjoint({x["id"] for x in p2})
    opts = admin.get(f"{API}/admin/reports/options").json()
    assert "Camisetas" in opts["categories"] and opts["users"][0]["name"] == "Felipe" and any(a["code"] == "stock.sale" for a in opts["actions"])


def test_relatorio_exporta_xlsx_e_csv_com_os_mesmos_filtros(admin):
    import io as _io

    from openpyxl import load_workbook

    p = new_product(admin, variants=[{"option1": "U", "qty": 5}])
    admin.post(f"{API}/admin/sales/counter", json={"lines": [{"variant_id": p["variants"][0]["id"], "qty": 1}]})
    x = admin.get(f"{API}/admin/reports/activity/export", params={"action": ["stock.sale"], "format": "xlsx"})
    assert x.status_code == 200 and "spreadsheetml" in x.headers["content-type"] and x.headers["content-disposition"].endswith('.xlsx"')
    wb = load_workbook(_io.BytesIO(x.content))
    ws = wb["Ações em produtos"]
    assert [c.value for c in ws[1]][:3] == ["Data e hora", "Ação", "Código"] and ws.max_row == 2
    row = [c.value for c in ws[2]]
    assert row[1] == "Venda" and row[3] == "Camiseta básica" and row[8] == -1 and row[11] == 79.9
    info = {r[0].value: r[1].value for r in wb["Filtros usados"].iter_rows()}
    assert info["Ações"] == "Venda" and info["Linhas"] == 1
    c = admin.get(f"{API}/admin/reports/activity/export", params={"format": "csv"})
    assert c.text.startswith("﻿Data e hora;Ação;") and "Venda;" in c.text and "79,90" in c.text and c.headers["content-disposition"].endswith('.csv"')


def test_relatorio_exige_login_e_nao_mostra_outra_loja(app, admin, client):
    assert client.get(f"{API}/admin/reports/activity").status_code == 401
    assert client.get(f"{API}/admin/reports/activity/export").status_code == 401
    p = new_product(admin, name="Só da loja A")
    admin.post(f"{API}/admin/sales/counter", json={"lines": [{"variant_id": p["variants"][0]["id"], "qty": 1}]})
    with Session(app.state.engine) as s:
        m2 = merchants.create_merchant(s, store_name="Loja Parceira")
        u = User(email="outra@loja.test", name="Outra", password_hash=hash_password("outra-senha-123"))
        s.add(u)
        s.flush()
        s.add(Membership(user_id=u.id, merchant_id=m2.id, role="owner"))
        s.commit()
        uid = u.id
    other = TestClient(app)
    other.post(f"{API}/auth/login", json={"email": "outra@loja.test", "password": "outra-senha-123"})
    r = other.get(f"{API}/admin/reports/activity", params={"product_id": p["id"]}).json()
    assert r["items"] == [] and r["total"] == 0 and r["summary"]["sold_units"] == 0
    assert other.get(f"{API}/admin/reports/options").json()["users"] == [{"id": uid, "name": "Outra"}]
    from openpyxl import load_workbook
    import io as _io
    ws = load_workbook(_io.BytesIO(other.get(f"{API}/admin/reports/activity/export").content))["Ações em produtos"]
    assert ws.max_row == 1  # só o cabeçalho


def test_produtos_aleatorios_sao_diferentes_e_saem_com_os_exemplos(app, admin):
    from dever_api.demo import MARK, remove_demo, seed_random

    with Session(app.state.engine) as s:
        n1 = seed_random(s, app.state.settings.media_dir, 30, with_photos=False)
        n2 = seed_random(s, app.state.settings.media_dir, 30, with_photos=False)
        s.commit()
    assert n1 == 30 and n2 == 30
    items = admin.get(f"{API}/admin/products", params={"limit": 200}).json()
    rows = items["items"] if isinstance(items, dict) else items
    names = [r["name"] for r in rows if r["supplier"] == MARK] if rows and "supplier" in rows[0] else [r["name"] for r in rows]
    assert len(names) >= 60 and len(set(names)) == len(names)  # nenhum nome repetido, nem entre as duas rodadas
    with Session(app.state.engine) as s:
        assert remove_demo(s) == 60


# ------------------------------------------------------------------ topo da loja: texto, banner fixo, carrossel
def _img(w=1920, h=720, color=(200, 40, 40)):
    import io as _io

    from PIL import Image

    buf = _io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, "JPEG")
    return buf.getvalue()


def test_topo_da_loja_texto_banner_e_carrossel(app, admin, client):
    API_ = API
    pub = lambda: client.get(f"{API_}/public/store").json()["hero"]  # noqa: E731
    assert pub() == {"mode": "text", "interval": 5, "slides": []}

    assert admin.post(f"{API_}/admin/hero/slides", files={"file": ("a.txt", b"nao e imagem", "text/plain")}).status_code == 422
    r1 = admin.post(f"{API_}/admin/hero/slides", files={"file": ("a.jpg", _img(), "image/jpeg")})
    assert r1.status_code == 200 and r1.json()["note"] == "" and len(r1.json()["slides"]) == 1
    r2 = admin.post(f"{API_}/admin/hero/slides", files={"file": ("b.jpg", _img(900, 500), "image/jpeg")})
    assert "borrada" in r2.json()["note"]
    a, b = [s["id"] for s in r2.json()["slides"]]
    media = app.state.settings.media_dir
    from PIL import Image
    assert Image.open(media / r1.json()["slides"][0]["image"].split("/")[-1]).size == (1920, 720)

    # enquanto o modo é texto, nada aparece na loja
    assert pub()["mode"] == "text"
    assert admin.put(f"{API_}/admin/profile", json={"hero_mode": "banner"}).json()["hero_mode"] == "banner"
    h = pub()
    assert h["mode"] == "banner" and [s["id"] for s in h["slides"]] == [a]  # banner fixo = só a primeira
    assert admin.put(f"{API_}/admin/profile", json={"hero_mode": "carousel", "hero_interval": 7}).status_code == 200
    h = pub()
    assert h["mode"] == "carousel" and h["interval"] == 7 and [s["id"] for s in h["slides"]] == [a, b]

    # texto, botão e link; links perigosos são recusados
    ok = admin.patch(f"{API_}/admin/hero/slides/{a}", json={"title": "Coleção verão", "subtitle": "Até 30% off", "button_label": "Ver agora", "link": "#produtos"})
    assert ok.status_code == 200
    for bad in ("javascript:alert(1)", "//evil.com", "ftp://x.com/a", "meu site"):
        assert admin.patch(f"{API_}/admin/hero/slides/{a}", json={"link": bad}).status_code == 422
    assert admin.patch(f"{API_}/admin/hero/slides/{a}", json={"link": "https://instagram.com/dever_felps"}).status_code == 200
    s0 = pub()["slides"][0]
    assert (s0["title"], s0["button_label"], s0["link"]) == ("Coleção verão", "Ver agora", "https://instagram.com/dever_felps") and s0["mobile"] == ""

    # versão para celular, ordem, desligar uma imagem
    m = admin.post(f"{API_}/admin/hero/slides/{a}/image", params={"kind": "tall"}, files={"file": ("m.jpg", _img(1080, 1350), "image/jpeg")}).json()
    assert m["slides"][0]["mobile"].startswith("/media/hero-")
    assert Image.open(media / m["slides"][0]["mobile"].split("/")[-1]).size == (1080, 1350)
    assert [s["id"] for s in admin.post(f"{API_}/admin/hero/slides/order", json={"ids": [b, a]}).json()["slides"]] == [b, a]
    assert admin.post(f"{API_}/admin/hero/slides/order", json={"ids": [a]}).status_code == 409
    admin.patch(f"{API_}/admin/hero/slides/{b}", json={"active": False})
    h = pub()
    assert h["mode"] == "banner" and [s["id"] for s in h["slides"]] == [a]  # sobrou uma imagem ativa: vira banner fixo
    admin.patch(f"{API_}/admin/hero/slides/{a}", json={"active": False})
    assert pub()["mode"] == "text"  # nenhuma ativa: volta ao texto em vez de mostrar um buraco

    # outra loja não mexe nas imagens desta
    assert admin.put(f"{API_}/admin/profile", json={"hero_mode": "voando"}).status_code == 422
    assert client.get(f"{API_}/admin/hero").status_code == 401
    # apagar remove os arquivos
    arquivo = media / m["slides"][0]["mobile"].split("/")[-1]
    assert arquivo.exists()
    admin.delete(f"{API_}/admin/hero/slides/{a}/mobile")
    assert not arquivo.exists()
    left = admin.delete(f"{API_}/admin/hero/slides/{a}").json()
    assert [s["id"] for s in left["slides"]] == [b]
    for _ in range(8):
        admin.post(f"{API_}/admin/hero/slides", files={"file": ("c.jpg", _img(), "image/jpeg")})
    assert admin.post(f"{API_}/admin/hero/slides", files={"file": ("c.jpg", _img(), "image/jpeg")}).status_code == 422  # limite de 8


# ------------------------------------------------------------------ paginação
def test_loja_e_painel_paginam_com_tamanho_de_pagina_escolhido(app, admin, client):
    from dever_api.demo import seed_random

    with Session(app.state.engine) as s:
        seed_random(s, app.state.settings.media_dir, 30, with_photos=False)
        s.commit()
    p1 = client.get(f"{API}/public/products", params={"limit": 12}).json()
    assert p1["total"] == 30 and p1["pages"] == 3 and p1["page"] == 1 and len(p1["items"]) == 12 and p1["limit"] == 12 and p1["catalog_total"] == 30
    p3 = client.get(f"{API}/public/products", params={"limit": 12, "page": 3}).json()
    assert len(p3["items"]) == 6
    ids = [i["id"] for pg in (1, 2, 3) for i in client.get(f"{API}/public/products", params={"limit": 12, "page": pg}).json()["items"]]
    assert len(ids) == len(set(ids)) == 30  # nenhuma repetida, nenhuma perdida
    assert client.get(f"{API}/public/products", params={"limit": 12, "page": 99}).json()["page"] == 3  # página fora do fim vai para a última
    assert client.get(f"{API}/public/products", params={"limit": 500}).json()["limit"] == 200
    assert sum(p1["counts"]["categories"].values()) == 30 and p1["featured"] is None  # sem foto não há destaque
    cat = next(iter(p1["counts"]["categories"]))
    f = client.get(f"{API}/public/products", params={"limit": 12, "category": cat}).json()
    assert f["total"] == p1["counts"]["categories"][cat] and f["catalog_total"] == 30  # filtro muda o total, não o catálogo
    mais_baratos = client.get(f"{API}/public/products", params={"limit": 5, "sort": "menor"}).json()["items"]
    assert [i["price_cents"] for i in mais_baratos] == sorted(i["price_cents"] for i in mais_baratos)

    a = admin.get(f"{API}/admin/products", params={"limit": 10, "offset": 20}).json()
    assert a["total"] == 30 and len(a["items"]) == 10
    assert admin.get(f"{API}/admin/products", params={"limit": 10, "offset": 30}).json()["items"] == []

    prod = new_product(admin, name="Para pedidos", variants=[{"option1": "U", "qty": 20}])
    for _ in range(7):
        assert buy(client, prod["variants"][0]["id"]).status_code == 200
    o1 = admin.get(f"{API}/admin/orders", params={"status": "todos", "limit": 5}).json()
    o2 = admin.get(f"{API}/admin/orders", params={"status": "todos", "limit": 5, "offset": 5}).json()
    assert o1["total"] == 7 == o1["counts"]["todos"] and len(o1["items"]) == 5 and len(o2["items"]) == 2
    assert {i["id"] for i in o1["items"]}.isdisjoint({i["id"] for i in o2["items"]})
    assert admin.get(f"{API}/admin/orders", params={"status": "pago"}).json()["total"] == 0


def test_produtos_parecidos_do_mais_proximo_ao_mais_distante_e_completam_a_fila(app, admin, client):
    from dever_api.demo import seed_random

    with Session(app.state.engine) as s:
        seed_random(s, app.state.settings.media_dir, 40, with_photos=False)
        s.commit()
    catalogo = client.get(f"{API}/public/products", params={"limit": 200}).json()
    por_cat: dict[str, list] = {}
    for i in catalogo["items"]:
        por_cat.setdefault(i["category"], []).append(i)
    cat = max(por_cat, key=lambda c: len(por_cat[c]))
    base = por_cat[cat][0]
    rel = client.get(f"{API}/public/products/{base['id']}").json()["related"]
    assert 4 < len(rel) <= 12  # mais do que os 4 de antes: o carrossel tem continuidade
    assert base["id"] not in [r["id"] for r in rel] and len({r["id"] for r in rel}) == len(rel)
    assert all(r["available"] > 0 for r in rel)
    mesma = [r["category"] == cat for r in rel]
    assert mesma == sorted(mesma, reverse=True)  # primeiro todos da mesma categoria, depois os demais
    disponiveis = [i for i in por_cat[cat] if i["id"] != base["id"] and i["available"] > 0]  # esgotado não entra no carrossel
    assert sum(mesma) == min(len(disponiveis), 12)
    do_cat = [r["price_cents"] for r in rel if r["category"] == cat]
    dist = [abs(p - base["price_cents"]) for p in do_cat]
    assert dist == sorted(dist)  # dentro da categoria, o preço mais próximo vem antes


def test_clientes_agrupados_pelo_whatsapp_do_mais_quente_ao_mais_frio(app, admin, client):
    from datetime import timedelta

    from dever_api.modules.orders.models import Order

    p = new_product(admin, variants=[{"option1": "M", "qty": 50}])
    vid = p["variants"][0]["id"]

    def pedido(nome, tel, qty=1, confirmar=True):
        resp = buy(client, vid, qty, name=nome, phone=tel)
        assert resp.status_code == 200, resp.text
        token = resp.json()["token"]
        oid = client.get(f"{API}/public/orders/{token}").json()["orders"][0]["id"]
        if confirmar:
            assert admin.post(f"{API}/admin/orders/{oid}/confirm-payment").status_code == 200
        return oid

    a1, a2, a3 = (pedido("Ana Lima", "11999990001", 2) for _ in range(3))  # fiel e recente
    b1 = pedido("Bia Souza", "11999990002")                                  # 1 pedido, antigo
    pedido("Caio Dias", "11999990003", confirmar=False)                      # não pagou: não conta
    d1 = pedido("Duda Reis", "11999990004")                                  # pago, depois cancelado: não conta
    assert admin.post(f"{API}/admin/orders/{d1}/cancel", json={}).status_code == 200
    with Session(app.state.engine) as s:  # envelhece a compra da Bia em 150 dias
        o = s.get(Order, b1)
        o.paid_at = o.paid_at - timedelta(days=150)
        s.commit()

    r = admin.get(f"{API}/admin/customers").json()
    nomes = [c["name"] for c in r["items"]]
    assert nomes == ["Ana Lima", "Bia Souza"] and r["total"] == 2  # só quem pagou e não cancelou
    ana, bia = r["items"]
    assert ana["orders"] == 3 and ana["loyal"] and ana["segment"] == "quente" and ana["days_since"] == 0
    assert ana["spent_cents"] >= 3 * 2 * 7990
    assert ana["avg_cents"] * 3 in range(ana["spent_cents"] - 2, ana["spent_cents"] + 3)
    assert bia["orders"] == 1 and bia["segment"] == "frio" and bia["days_since"] >= 149 and ana["score"] > bia["score"]
    assert r["summary"]["customers"] == 2 and r["summary"]["repeat"] == 1 and r["summary"]["quentes"] == 1 and r["summary"]["frios"] == 1
    assert r["summary"]["revenue_cents"] == ana["spent_cents"] + bia["spent_cents"]

    assert [c["name"] for c in admin.get(f"{API}/admin/customers", params={"segment": "frio"}).json()["items"]] == ["Bia Souza"]
    assert [c["name"] for c in admin.get(f"{API}/admin/customers", params={"q": "0002"}).json()["items"]] == ["Bia Souza"]
    assert [c["name"] for c in admin.get(f"{API}/admin/customers", params={"q": "ana"}).json()["items"]] == ["Ana Lima"]
    assert admin.get(f"{API}/admin/customers", params={"sort": "recente"}).json()["items"][0]["name"] == "Ana Lima"
    assert len(admin.get(f"{API}/admin/customers", params={"limit": 1, "offset": 1}).json()["items"]) == 1

    hist = admin.get(f"{API}/admin/customers/{ana['key']}/orders").json()["items"]
    assert len(hist) == 3 and {h["id"] for h in hist} == {a1, a2, a3}

    csv_ = admin.get(f"{API}/admin/customers/export.csv", params={"segment": "quente"})
    assert csv_.status_code == 200 and "Ana Lima" in csv_.text and "Bia Souza" not in csv_.text and csv_.text.startswith("﻿Cliente;WhatsApp")


def test_clientes_so_aparecem_para_quem_esta_logado_e_para_a_propria_loja(client):
    assert client.get(f"{API}/admin/customers").status_code == 401
    assert client.get(f"{API}/admin/customers/export.csv").status_code == 401


def test_aviso_ao_entrar_na_loja_liga_desliga_e_aparece_so_na_vitrine(admin, client):
    assert admin.get(f"{API}/admin/profile").json()["notice_enabled"] is False  # loja nova começa sem aviso
    r = admin.put(f"{API}/admin/profile", json={"notice_enabled": True, "notice_text": "  Compras para Alumínio-SP chegam em menos de 24 horas.  "})
    assert r.status_code == 200 and r.json()["notice_enabled"] is True
    pub = client.get(f"{API}/public/store").json()
    assert pub["notice_enabled"] is True and pub["notice_text"] == "Compras para Alumínio-SP chegam em menos de 24 horas."
    admin.put(f"{API}/admin/profile", json={"notice_text": "x" * 400})
    assert len(client.get(f"{API}/public/store").json()["notice_text"]) == 160
    admin.put(f"{API}/admin/profile", json={"notice_enabled": False})
    assert client.get(f"{API}/public/store").json()["notice_enabled"] is False


def test_preco_original_riscado_aparece_na_loja_e_no_carrinho_mas_o_cliente_paga_o_preco_de_venda(admin, client):
    p = new_product(admin, variants=[{"option1": "M", "qty": 5}, {"option1": "G", "qty": 5}])
    pid, price = p["id"], p["price_cents"]
    assert p["compare_at_cents"] is None and p["discount_pct"] == 0

    # não pode ser igual nem menor que o preço de venda
    for ruim in (price, price - 1):
        assert admin.patch(f"{API}/admin/products/{pid}", json={"compare_at_cents": ruim}).status_code == 422
    de = price * 5 // 4  # 25% acima
    r = admin.patch(f"{API}/admin/products/{pid}", json={"compare_at_cents": de})
    assert r.status_code == 200 and r.json()["compare_at_cents"] == de and r.json()["discount_pct"] == round((1 - price / de) * 100)

    pub = client.get(f"{API}/public/products/{pid}").json()
    assert pub["price_cents"] == price and pub["compare_at_cents"] == de and pub["discount_pct"] == 20
    assert all(v["compare_at_cents"] == de for v in pub["variants"])
    card = next(i for i in client.get(f"{API}/public/products").json()["items"] if i["id"] == pid)
    assert card["compare_at_cents"] == de and card["discount_pct"] == 20

    # carrinho: mostra o riscado, soma a economia e cobra o preço de venda
    vid = pub["variants"][0]["id"]
    cart = client.post(f"{API}/public/cart/check", json={"lines": [{"variant_id": vid, "qty": 2}]}).json()
    assert cart["lines"][0]["unit_price_cents"] == price and cart["lines"][0]["compare_at_cents"] == de
    assert cart["subtotal_cents"] == 2 * price and cart["savings_cents"] == 2 * (de - price)

    # opção com preço próprio não mostra desconto (o "de" vale para o preço do produto)
    g = pub["variants"][1]["id"]
    assert admin.patch(f"{API}/admin/variants/{g}", json={"price_cents": price + 1000}).status_code == 200
    pub2 = client.get(f"{API}/public/products/{pid}").json()
    assert [v["compare_at_cents"] for v in pub2["variants"]] == [de, None]

    # subir o preço de venda acima do antigo "de" encerra a promoção sozinho
    assert admin.patch(f"{API}/admin/products/{pid}", json={"price_cents": de + 100}).json()["compare_at_cents"] is None
    assert admin.patch(f"{API}/admin/products/{pid}", json={"price_cents": price, "compare_at_cents": de}).json()["compare_at_cents"] == de

    # tirar o desconto
    assert admin.patch(f"{API}/admin/products/{pid}", json={"clear_compare_at": True}).json()["compare_at_cents"] is None
    assert client.get(f"{API}/public/products/{pid}").json()["compare_at_cents"] is None

    # criar já com desconto; o cadastro valida
    base = {"name": "Camisa promo", "type_id": p["type"]["id"], "price_cents": 9990, "variants": [{"option1": "M", "qty": 1}]}
    assert admin.post(f"{API}/admin/products", json={**base, "compare_at_cents": 9990}).status_code == 422
    ok = admin.post(f"{API}/admin/products", json={**base, "compare_at_cents": 14990})
    assert ok.status_code == 200 and ok.json()["discount_pct"] == 33


# ------------------------------------------------------------------ WhatsApp: compra, promoções, perguntas frequentes
def test_compra_gera_uma_mensagem_com_agradecimento_e_link_de_acompanhamento(admin, client):
    set_profile(admin, whatsapp="(15) 98888-7777", public_url="https://dever.example")
    vid = new_product(admin)["variants"][0]["id"]
    token = buy(client, vid).json()["token"]
    msgs = admin.get(f"{API}/admin/whatsapp/messages", params={"kind": "compra"}).json()
    assert msgs["total"] == 1
    m = msgs["items"][0]
    assert m["status"] == "pendente" and m["phone"] == "5515999991234" and m["name"] == "Maria Souza"
    assert "Obrigado" in m["body"] and "Maria" in m["body"] and f"https://dever.example/pedido/{token}" in m["body"] and "(15) 98888-7777" in m["body"]
    assert "não enviaremos novas mensagens" in m["body"]
    ov = admin.get(f"{API}/admin/whatsapp").json()
    assert ov["mode"] == "manual" and ov["pending_purchase"] == 1 and ov["support_phone"] == "5515988887777" and ov["contacts"] == 0
    assert "token" not in str(ov).lower().replace("template", "")  # nada de credencial na resposta
    # modo manual: a loja envia pelo painel e marca como enviada
    assert admin.post(f"{API}/admin/whatsapp/messages/{m['id']}/status", json={"status": "enviada"}).json()["status"] == "enviada"
    assert admin.get(f"{API}/admin/whatsapp").json()["pending_purchase"] == 0


def test_envio_automatico_pela_meta_usa_modelo_com_variaveis_e_tenta_de_novo_ate_3_vezes(app, admin, client):
    from dataclasses import replace

    from dever_api.modules.messaging import service as ms

    set_profile(admin, whatsapp="(15) 98888-7777", public_url="https://dever.example")
    vid = new_product(admin)["variants"][0]["id"]
    token = buy(client, vid).json()["token"]
    manual = app.state.settings
    calls = []

    def ok(url, headers, payload):
        calls.append((url, headers, payload))
        return {"messages": [{"id": "wamid.ABC"}]}

    with Session(app.state.engine) as s:  # modo manual: nada é enviado
        assert ms.send_pending(s, manual, post=ok) == {"sent": 0, "failed": 0} and not calls
    meta = replace(manual, whatsapp_mode="meta", whatsapp_token="TOKEN-DE-TESTE", whatsapp_phone_id="123456")

    def down(url, headers, payload):
        raise RuntimeError("Sem conexão com a Meta: teste")

    with Session(app.state.engine) as s:
        for i in range(3):
            assert ms.send_pending(s, meta, post=down)["failed"] == 1
            s.commit()
        assert ms.send_pending(s, meta, post=ok) == {"sent": 0, "failed": 0}  # desistiu depois da 3ª falha
    assert admin.get(f"{API}/admin/whatsapp/messages", params={"status": "falhou"}).json()["items"][0]["error"].startswith("Sem conexão")
    mid = admin.get(f"{API}/admin/whatsapp/messages").json()["items"][0]["id"]
    admin.post(f"{API}/admin/whatsapp/messages/{mid}/status", json={"status": "pendente"})
    with Session(app.state.engine) as s:
        from dever_api.modules.messaging.models import OutboundMessage

        s.get(OutboundMessage, mid).attempts = 0
        s.commit()
        assert ms.send_pending(s, meta, post=ok) == {"sent": 1, "failed": 0}
        s.commit()
    url, headers, payload = calls[0]
    assert url.endswith("/123456/messages") and headers["Authorization"] == "Bearer TOKEN-DE-TESTE"
    assert payload["to"] == "5515999991234" and payload["type"] == "template" and payload["template"]["name"] == "dever_confirmacao_compra"
    params = [p["text"] for p in payload["template"]["components"][0]["parameters"]]
    assert params[0] == "Maria" and params[3] == f"https://dever.example/pedido/{token}" and params[4] == "(15) 98888-7777"
    sent = admin.get(f"{API}/admin/whatsapp/messages", params={"status": "enviada"}).json()["items"][0]
    assert sent["error"] == "" and sent["sent_at"]


def test_promocoes_so_para_quem_aceitou_com_pausa_entre_envios_e_saida_a_qualquer_momento(admin, client):
    set_profile(admin, public_url="https://dever.example")
    vid = new_product(admin, variants=[{"option1": "M", "qty": 30}])["variants"][0]["id"]
    buy(client, vid, name="Ana Lima", phone="11999990001", marketing_opt_in=True)
    t_bia = buy(client, vid, name="Bia Souza", phone="11999990002").json()["token"]  # não marcou
    assert [c["name"] for c in admin.get(f"{API}/admin/whatsapp/contacts").json()["items"]] == ["Ana Lima"]
    # Bia aceita depois, pela página do pedido
    assert client.get(f"{API}/public/orders/{t_bia}").json()["marketing_opt_in"] is False
    assert client.post(f"{API}/public/orders/{t_bia}/marketing", json={"opt_in": True}).status_code == 200
    assert client.get(f"{API}/public/orders/{t_bia}").json()["marketing_opt_in"] is True
    # a loja anota um cliente do balcão (precisa confirmar o aceite)
    assert admin.post(f"{API}/admin/whatsapp/contacts", json={"name": "Caio Dias", "phone": "(11) 99999-0003"}).status_code == 422
    assert admin.post(f"{API}/admin/whatsapp/contacts", json={"name": "Caio Dias", "phone": "(11) 99999-0003", "confirmed": True}).status_code == 200
    assert admin.post(f"{API}/admin/whatsapp/contacts", json={"name": "Dedé", "phone": "123", "confirmed": True}).status_code == 422
    ctt = admin.get(f"{API}/admin/whatsapp/contacts").json()
    assert ctt["opted_in"] == 3 and {c["source"] for c in ctt["items"]} == {"compra", "pedido", "loja"}

    assert admin.post(f"{API}/admin/whatsapp/campaigns", json={"title": "x", "body": "Oferta"}).status_code == 422
    r = admin.post(f"{API}/admin/whatsapp/campaigns", json={"title": "Liquidação de novembro", "body": "Oi, {nome}! Tudo com 20% off na {loja}: {link}"}).json()
    assert r["recipients"] == 3
    msgs = admin.get(f"{API}/admin/whatsapp/messages", params={"kind": "promocao"}).json()["items"]
    ana = next(m for m in msgs if m["name"] == "Ana Lima")
    assert ana["body"].startswith("Oi, Ana! Tudo com 20% off na Dever: https://dever.example") and ana["body"].rstrip().endswith("responda SAIR.")
    # Bia pede para sair: a mensagem pendente dela é cancelada e ela fica fora da próxima campanha
    assert client.post(f"{API}/public/orders/{t_bia}/marketing", json={"opt_in": False}).status_code == 200
    bia = admin.get(f"{API}/admin/whatsapp/messages", params={"kind": "promocao", "status": "ignorada"}).json()["items"]
    assert [m["name"] for m in bia] == ["Bia Souza"]
    # a loja marca o envio para Ana; uma nova campanha logo em seguida pula quem já recebeu há menos de 7 dias
    assert admin.post(f"{API}/admin/whatsapp/messages/{ana['id']}/status", json={"status": "enviada"}).status_code == 200
    r2 = admin.post(f"{API}/admin/whatsapp/campaigns", json={"title": "Segunda", "body": "Mais uma oferta imperdível para você"}).json()
    assert r2["recipients"] == 1 and r2["skipped_recent"] == 1  # só o Caio
    camps = admin.get(f"{API}/admin/whatsapp/campaigns").json()
    assert camps[1]["sent"] == 1 and camps[1]["pending"] == 1 and camps[1]["ignored"] == 1
    assert admin.delete(f"{API}/admin/whatsapp/campaigns/{camps[1]['id']}").status_code == 409  # já enviou: fica no histórico
    assert admin.delete(f"{API}/admin/whatsapp/campaigns/{camps[0]['id']}").status_code == 200
    # a loja também pode tirar alguém da lista
    caio = next(c for c in admin.get(f"{API}/admin/whatsapp/contacts").json()["items"] if c["name"] == "Caio Dias")
    assert admin.post(f"{API}/admin/whatsapp/contacts/{caio['id']}/optout").status_code == 200
    assert admin.get(f"{API}/admin/whatsapp/contacts", params={"only_in": True}).json()["opted_in"] == 1
    assert client.post(f"{API}/public/orders/naoexiste/marketing", json={"opt_in": True}).status_code == 404


def test_promocao_pode_ser_filtrada_pela_temperatura_do_cliente(admin, client):
    vid = new_product(admin, variants=[{"option1": "M", "qty": 30}])["variants"][0]["id"]
    for nome, tel in (("Ana Lima", "11999990001"), ("Bia Souza", "11999990002")):
        t = buy(client, vid, name=nome, phone=tel, marketing_opt_in=True).json()["token"]
        oid = client.get(f"{API}/public/orders/{t}").json()["orders"][0]["id"]
        admin.post(f"{API}/admin/orders/{oid}/confirm-payment")
    admin.post(f"{API}/admin/whatsapp/contacts", json={"name": "Caio Dias", "phone": "11999990003", "confirmed": True})  # nunca comprou
    assert all(c["promo"] for c in admin.get(f"{API}/admin/customers").json()["items"]) and "Aceita promoções" in admin.get(f"{API}/admin/customers/export.csv").text
    cards = [o for col in admin.get(f"{API}/admin/deliveries").json()["columns"] for o in col["orders"]]  # o entregador abre o WhatsApp com este número
    assert {o["customer"]["phone"] for o in cards} == {"5511999990001", "5511999990002"}
    camps = lambda seg: admin.post(f"{API}/admin/whatsapp/campaigns", json={"title": "Teste " + seg, "body": "Mensagem de teste para o grupo", "segment": seg}).json()
    assert camps("quente")["recipients"] == 2 and camps("frio")["recipients"] == 0
    assert admin.post(f"{API}/admin/whatsapp/campaigns", json={"title": "Teste", "body": "Mensagem de teste", "segment": "vip"}).status_code == 422
    assert admin.post(f"{API}/admin/whatsapp/campaigns", json={"title": "Teste", "body": "Veja {link}"}).status_code == 422  # sem endereço do site


def test_perguntas_frequentes_sugeridas_editaveis_e_publicas(admin, client):
    set_profile(admin, whatsapp="(15) 98888-7777", instagram="@dever_felps", hours="Seg a Sáb, 9h às 18h", delivery_eta="Chega em até 24 horas.", pickup_enabled=True, pickup_address="Rua A, 10")
    pub = client.get(f"{API}/public/faq").json()
    assert len(pub["items"]) >= 6 and any("24 horas" in i["answer"] for i in pub["items"]) and any("Rua A, 10" in i["answer"] for i in pub["items"])
    assert pub["contact"]["whatsapp"] == "5515988887777" and pub["contact"]["hours"].startswith("Seg")
    ad = admin.get(f"{API}/admin/faq").json()
    assert ad["suggested"] is True and len(ad["items"]) >= 6
    assert admin.put(f"{API}/admin/faq", json={"items": [{"question": "Ok?", "answer": ""}]}).status_code == 422
    assert admin.put(f"{API}/admin/faq", json={"items": [{"question": "Vocês têm tamanho G?", "answer": "Sim, de P ao GG."}, {"question": "Pergunta escondida", "answer": "Resposta", "active": False}, {"question": "", "answer": ""}]}).json() == {"saved": 2}
    ad = admin.get(f"{API}/admin/faq").json()
    assert ad["suggested"] is False and [i["question"] for i in ad["items"]] == ["Vocês têm tamanho G?", "Pergunta escondida"]
    assert [i["question"] for i in client.get(f"{API}/public/faq").json()["items"]] == ["Vocês têm tamanho G?"]
    assert client.put(f"{API}/admin/faq", json={"items": []}).status_code == 401 and client.get(f"{API}/admin/whatsapp").status_code == 401
