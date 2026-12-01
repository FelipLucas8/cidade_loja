"""Pix pelo Asaas (QR Code estático) e confirmação automática por webhook. Nada sai para a internet: o HTTP é simulado."""
import dataclasses

from tests.test_api import API, PIX_CPF, admin, app, buy, client, new_product, set_profile  # noqa: F401
from tests.test_partners import checkout, setup_world  # noqa: F401

TOKEN = "x" * 40
FAKE_PAYLOAD = "00020126580014br.gov.bcb.pix0136chave-teste5204000053039865802BR5909CIDADELOJA6007ALUMINIO62070503***6304ABCD"


def turn_on(app, *, fail=False, bad_payload=False, tokens=True):
    """Liga o Asaas no app de teste e devolve a lista das chamadas feitas a ele."""
    calls = []
    app.state.settings = dataclasses.replace(app.state.settings, asaas_api_key="chave-de-teste", asaas_env="sandbox", asaas_pix_key="minha-chave-pix", asaas_webhook_token=TOKEN if tokens else "")

    def fake(method, url, headers, payload=None):
        if fail:
            raise RuntimeError("fora do ar")
        calls.append({"method": method, "url": url, "headers": headers, "payload": payload})
        return {"id": f"pix_qr_{len(calls)}", "payload": "abc" if bad_payload else FAKE_PAYLOAD, "encodedImage": "xxx"}

    app.state.asaas_http = fake
    return calls


def event(qr, value, name="PAYMENT_RECEIVED"):
    return {"event": name, "payment": {"id": "pay_1", "value": value, "pixQrCodeId": qr, "status": "RECEIVED"}}


def hook(client, body, token=TOKEN):
    return client.post(f"{API}/webhooks/asaas", json=body, headers={"asaas-access-token": token} if token is not None else {})


def one_order(admin, client, qty=1):
    set_profile(admin, pix_key=PIX_CPF, pix_name="Dever", city="Sorocaba", delivery_fee_cents=1500)
    p = new_product(admin, variants=[{"option1": "M", "qty": 5}])
    token = buy(client, p["variants"][0]["id"], qty).json()["token"]
    t = client.get(f"{API}/public/orders/{token}").json()
    return p, token, t


def test_pix_nasce_no_asaas_com_o_valor_exato(admin, app, client):
    calls = turn_on(app)
    p, token, t = one_order(admin, client)
    assert t["pix"]["code"] == FAKE_PAYLOAD and "<svg" in t["pix"]["qr_svg"]
    c = calls[0]
    assert c["method"] == "POST" and c["url"] == "https://api-sandbox.asaas.com/v3/pix/qrCodes/static"
    assert c["headers"]["access_token"] == "chave-de-teste"
    assert c["payload"]["value"] == 79.90 + 15.00 and c["payload"]["addressKey"] == "minha-chave-pix"
    assert c["payload"]["expirationSeconds"] > 0
    assert "Dever" not in c["payload"]["description"]  # nada da origem da peça vai para o texto do Pix


def test_sem_configurar_tudo_segue_o_pix_manual(admin, app, client):
    app.state.settings = dataclasses.replace(app.state.settings, asaas_api_key="so-a-chave")  # faltam a chave Pix e o token
    called = []
    app.state.asaas_http = lambda *a, **k: called.append(1)
    p, token, t = one_order(admin, client)
    assert not called and t["pix"]["code"].startswith("000201") and t["pix"]["code"] != FAKE_PAYLOAD


def test_se_o_asaas_falha_o_cliente_ainda_recebe_o_pix_manual(admin, app, client):
    turn_on(app, fail=True)
    p, token, t = one_order(admin, client)
    assert t["pix"]["code"].startswith("000201")
    assert admin.post(f"{API}/admin/orders/{t['orders'][0]['id']}/confirm-payment").status_code == 200  # confirmação manual continua


def test_resposta_estranha_do_asaas_tambem_cai_no_pix_manual(admin, app, client):
    turn_on(app, bad_payload=True)
    p, token, t = one_order(admin, client)
    assert t["pix"]["code"].startswith("000201") and t["pix"]["code"] != "abc"


def test_webhook_exige_o_token(admin, app, client):
    turn_on(app)
    assert hook(client, event("x", 1.0), token=None).status_code == 401
    assert hook(client, event("x", 1.0), token="errado").status_code == 401
    assert hook(client, event("x", 1.0), token=TOKEN).status_code == 200


def test_webhook_desligado_sem_token_configurado(admin, app, client):
    turn_on(app, tokens=False)
    assert hook(client, event("x", 1.0), token="qualquer").status_code == 503
    assert hook(client, event("x", 1.0), token="").status_code == 503


def test_pagamento_confirma_o_pedido_e_baixa_o_estoque(admin, app, client):
    turn_on(app)
    p, token, t = one_order(admin, client, qty=2)
    oid = t["orders"][0]["id"]
    total = t["total_cents"] / 100
    r = hook(client, event("pix_qr_1", total))
    assert r.status_code == 200 and r.json()["confirmed"] == 1
    st = client.get(f"{API}/public/orders/{token}").json()["orders"][0]
    assert st["status"] == "pago"
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"] == {"total": 3, "store": 0, "online": 3, "reserved": 0}
    ev = admin.get(f"{API}/admin/orders/{oid}").json()["events"]
    assert [e["actor"] for e in ev if e["status"] == "pago"] == ["asaas"]
    # o Asaas costuma reenviar: o segundo aviso (mesmo evento ou PAYMENT_CONFIRMED) não faz nada
    for name in ("PAYMENT_RECEIVED", "PAYMENT_CONFIRMED"):
        r = hook(client, event("pix_qr_1", total, name))
        assert r.status_code == 200 and r.json()["confirmed"] == 0
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"]["total"] == 3
    assert len([e for e in admin.get(f"{API}/admin/orders/{oid}").json()["events"] if e["status"] == "pago"]) == 1


def test_valor_diferente_nao_confirma_e_avisa_a_loja(admin, app, client):
    turn_on(app)
    p, token, t = one_order(admin, client)
    oid = t["orders"][0]["id"]
    r = hook(client, event("pix_qr_1", 1.00))
    assert r.status_code == 200 and r.json()["confirmed"] == 0
    o = admin.get(f"{API}/admin/orders/{oid}").json()
    assert o["status"] == "aguardando_pagamento" and any("confira" in e["note"].lower() for e in o["events"])
    hook(client, event("pix_qr_1", 1.00))  # reenvio não duplica o aviso
    assert len([e for e in admin.get(f"{API}/admin/orders/{oid}").json()["events"] if "R$ 1.00" in e["note"]]) == 1


def test_eventos_e_cobrancas_de_fora_sao_ignorados(admin, app, client):
    turn_on(app)
    p, token, t = one_order(admin, client)
    r = hook(client, event("pix_qr_1", 94.9, "PAYMENT_OVERDUE"))
    assert r.json().get("ignored") == "evento"
    r = hook(client, event("pix_qr_999", 94.9))
    assert r.status_code == 200 and r.json().get("ignored") == "sem pedido"
    r = hook(client, {"event": "PAYMENT_RECEIVED", "payment": {"id": "pay_x", "value": 10}})  # cobrança que não veio de um QR da loja
    assert r.status_code == 200 and r.json().get("ignored") == "sem pedido"
    assert client.get(f"{API}/public/orders/{token}").json()["orders"][0]["status"] == "aguardando_pagamento"


def test_pagamento_depois_do_cancelamento_avisa_para_devolver(admin, app, client):
    turn_on(app)
    p, token, t = one_order(admin, client)
    oid = t["orders"][0]["id"]
    assert admin.post(f"{API}/admin/orders/{oid}/cancel", json={"note": "teste"}).status_code == 200
    r = hook(client, event("pix_qr_1", t["total_cents"] / 100))
    assert r.status_code == 200 and r.json()["confirmed"] == 0 and r.json()["attention"] == 1
    o = admin.get(f"{API}/admin/orders/{oid}").json()
    assert o["status"] == "cancelado" and any("Devolva o dinheiro" in e["note"] for e in o["events"])
    assert admin.get(f"{API}/admin/products/{p['id']}").json()["stock"]["total"] == 5  # estoque não foi mexido


def test_reserva_vencida_nao_confirma_sozinho(admin, app, client):
    from sqlalchemy.orm import Session
    from dever_api.modules.inventory import service as inv
    turn_on(app)
    p, token, t = one_order(admin, client)
    with Session(app.state.engine) as s:  # a tarefa agendada soltou a reserva antes de o aviso chegar
        for rid in s.scalars(inv.sa.select(inv.StockReservation.id)):
            inv.release_reservation(s, rid)
        s.commit()
    r = hook(client, event("pix_qr_1", t["total_cents"] / 100))
    assert r.status_code == 200 and r.json()["confirmed"] == 0 and r.json()["attention"] == 1
    assert client.get(f"{API}/public/orders/{token}").json()["orders"][0]["status"] == "aguardando_pagamento"


def test_compra_com_peca_de_parceira_confirma_os_dois_pedidos(admin, app, client):
    turn_on(app)
    made, pc, pp, own = setup_world(admin, app)
    set_profile(admin, delivery_fee_cents=0)
    token = checkout(client, [{"variant_id": pp["variants"][0]["id"], "qty": 1}, {"variant_id": own["variants"][0]["id"], "qty": 1}])
    t = client.get(f"{API}/public/orders/{token}").json()
    assert len(t["orders"]) == 2 and t["pix"]["code"] == FAKE_PAYLOAD
    r = hook(client, event("pix_qr_1", t["total_cents"] / 100))
    assert r.json()["confirmed"] == 2
    assert {o["status"] for o in client.get(f"{API}/public/orders/{token}").json()["orders"]} == {"pago"}
    st = pc.get(f"{API}/admin/statement").json()
    assert st["lines"][0]["gross_cents"] == 10000 and st["lines"][0]["status"] == "pago"
