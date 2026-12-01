"""WhatsApp da loja.

Dois números, dois papéis (para o custo ficar baixo e a conversa organizada):
  • Número de ACOMPANHAMENTO: manda sozinho UMA mensagem por compra (agradecimento + link). Só isso.
    Pode ser enviado pela API oficial da Meta (WHATSAPP_MODE=meta) ou, no modo manual, pelo painel.
  • Número de ATENDIMENTO E PROMOÇÕES: é o WhatsApp que aparece na loja (Configurações → WhatsApp).
    As promoções saem dele, com clique da loja em cada cliente, e só para quem aceitou.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from datetime import timedelta
from typing import Callable

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core import validators as v
from ...core.db import utcnow
from ...core.errors import AppError, NotFoundError
from ..merchants import service as merchants
from ..merchants.models import MerchantProfile
from ..orders.models import Checkout, Order
from .models import FaqItem, MarketingContact, OutboundMessage, PromoCampaign

MAX_ATTEMPTS = 3
PROMO_GAP_DAYS = 7
SEGMENTS = ("todos", "quente", "morno", "frio")
OPT_OUT_LINE = "Para não receber mais promoções, responda SAIR."
GRAPH_URL = "https://graph.facebook.com/v21.0"

# Texto que a loja cadastra na Meta como "modelo de mensagem" (categoria Utilidade). {{1}}…{{5}} são as variáveis.
TEMPLATE_TEXT = ("Olá, {{1}}! Obrigado pela sua compra na {{2}}. Seu pedido nº {{3}} foi recebido. "
                 "Acompanhe cada etapa (pagamento, separação e entrega) neste link: {{4}} "
                 "Toda atualização aparece nesse link e não enviaremos novas mensagens por aqui. "
                 "Dúvidas? Fale com a gente pelo WhatsApp {{5}}.")


# ------------------------------------------------------------------ utilidades
def phone55(raw: str) -> str:
    d = v.digits(raw)
    if len(d) in (10, 11):
        d = "55" + d
    return d


def phone_pretty(p: str) -> str:
    d = p[2:] if p.startswith("55") and len(p) > 11 else p
    if len(d) == 11:
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}) {d[2:6]}-{d[6:]}"
    return d


def first_name(name: str) -> str:
    return (name or "").strip().split(" ")[0].title() or "cliente"


def _one_line(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def tracking_link(session: Session, merchant_id: int, token: str) -> str:
    """Endereço do acompanhamento. Usa o site da loja; se estiver vazio, o da loja principal."""
    base = session.get(MerchantProfile, merchant_id).public_url
    if not base:
        base = session.get(MerchantProfile, merchants.default_merchant(session).id).public_url
    return f"{(base or '').rstrip('/')}/pedido/{token}"


def purchase_text(name: str, store: str, order_nos: list[int], link: str, support_phone: str) -> str:
    nos = ", ".join(str(n) for n in order_nos)
    contact = f"pelo WhatsApp {phone_pretty(support_phone)}" if support_phone else "pela loja"
    return (f"Olá, {first_name(name)}! Obrigado pela sua compra na {store}. Seu pedido nº {nos} foi recebido.\n\n"
            f"Acompanhe cada etapa (pagamento, separação e entrega) neste link:\n{link}\n\n"
            f"Toda atualização aparece nesse link e não enviaremos novas mensagens por aqui.\n"
            f"Dúvidas? Fale com a gente {contact}.")


# ------------------------------------------------------------------ consentimento
def set_consent(session: Session, merchant_id: int, phone: str, name: str, opted_in: bool, source: str) -> MarketingContact:
    phone = phone55(phone)
    c = session.scalar(sa.select(MarketingContact).where(MarketingContact.merchant_id == merchant_id, MarketingContact.phone == phone))
    now = utcnow()
    if c is None:
        c = MarketingContact(merchant_id=merchant_id, phone=phone, name=name, source=source)
        session.add(c)
    if name:
        c.name = name
    if opted_in and not c.opted_in:
        c.opted_in, c.opted_in_at, c.opted_out_at, c.source = True, now, None, source
    elif not opted_in and c.opted_in:
        c.opted_in, c.opted_out_at = False, now
        _ignore_pending_promos(session, merchant_id, phone)
    session.flush()
    return c


def _ignore_pending_promos(session: Session, merchant_id: int, phone: str) -> None:
    for m in session.scalars(sa.select(OutboundMessage).where(OutboundMessage.merchant_id == merchant_id, OutboundMessage.phone == phone,
                                                              OutboundMessage.kind == "promocao", OutboundMessage.status == "pendente")):
        m.status, m.error = "ignorada", "O cliente pediu para não receber."


def _checkout_merchants(session: Session, ck: Checkout) -> list[int]:
    return list(session.scalars(sa.select(Order.merchant_id).where(Order.checkout_id == ck.id).distinct().order_by(Order.merchant_id)))


def checkout_by_token(session: Session, token: str) -> Checkout:
    ck = session.scalar(sa.select(Checkout).where(Checkout.token == token))
    if ck is None:
        raise NotFoundError("Pedido não encontrado.")
    return ck


def set_checkout_consent(session: Session, token: str, opted_in: bool) -> dict:
    """O cliente aceita ou recusa promoções pela página do pedido."""
    ck = checkout_by_token(session, token)
    for mid in _checkout_merchants(session, ck):
        set_consent(session, mid, ck.customer_phone, ck.customer_name, opted_in, "pedido")
    return {"opted_in": opted_in}


def checkout_consent(session: Session, ck: Checkout) -> bool:
    ids = _checkout_merchants(session, ck)
    if not ids:
        return False
    return bool(session.scalar(sa.select(MarketingContact.id).where(MarketingContact.merchant_id == ids[0], MarketingContact.phone == ck.customer_phone, MarketingContact.opted_in.is_(True))))


# ------------------------------------------------------------------ mensagem de compra
def queue_purchase(session: Session, ck: Checkout, orders: list[Order], *, opt_in: bool) -> OutboundMessage:
    """Chamada na hora da compra: guarda a mensagem de agradecimento e, se o cliente marcou, o aceite de promoções."""
    # O cliente fala sempre com a Cidade Loja (a loja da plataforma), mesmo que a sacola tenha peças de lojas parceiras:
    # a mensagem, o aceite de promoções e o contato ficam com ela e nunca com o parceiro.
    mid = merchants.default_merchant(session).id
    if opt_in:
        set_consent(session, mid, ck.customer_phone, ck.customer_name, True, "compra")
    prof = session.get(MerchantProfile, mid)
    body = purchase_text(ck.customer_name, prof.store_name or "loja", [o.order_no for o in orders],
                         tracking_link(session, mid, ck.token), prof.whatsapp)
    msg = OutboundMessage(merchant_id=mid, kind="compra", dedupe_key=f"c{ck.id}", checkout_id=ck.id, phone=ck.customer_phone, name=ck.customer_name, body=body)
    session.add(msg)
    session.flush()
    return msg


def _http_post(url: str, headers: dict, payload: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={**headers, "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:  # noqa: S310  (endereço fixo da Meta)
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode()).get("error", {}).get("message", "")
        except Exception:
            detail = ""
        raise RuntimeError(f"A Meta recusou ({e.code}). {detail}".strip()) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Sem conexão com a Meta: {e.reason}") from None


def _template_params(session: Session, msg: OutboundMessage) -> list[str]:
    prof = session.get(MerchantProfile, msg.merchant_id)
    ck = session.get(Checkout, msg.checkout_id)
    nos = ", ".join(str(o) for o in session.scalars(sa.select(Order.order_no).where(Order.checkout_id == ck.id).order_by(Order.id)))
    link = tracking_link(session, msg.merchant_id, ck.token)
    return [first_name(msg.name), prof.store_name or "loja", nos, link, phone_pretty(prof.whatsapp) if prof.whatsapp else "da loja"]


def meta_ready(settings) -> bool:
    return settings.whatsapp_mode == "meta" and bool(settings.whatsapp_token and settings.whatsapp_phone_id)


def send_pending(session: Session, settings, post: Callable = _http_post) -> dict:
    """Envia as mensagens de compra pendentes pela API da Meta. No modo manual não faz nada (a loja envia pelo painel)."""
    if not meta_ready(settings):
        return {"sent": 0, "failed": 0}
    sent = failed = 0
    q = sa.select(OutboundMessage).where(OutboundMessage.kind == "compra", OutboundMessage.status == "pendente", OutboundMessage.attempts < MAX_ATTEMPTS).order_by(OutboundMessage.id).limit(50)
    for m in session.scalars(q).all():
        payload = {"messaging_product": "whatsapp", "to": m.phone, "type": "template",
                   "template": {"name": settings.whatsapp_template, "language": {"code": settings.whatsapp_lang},
                                "components": [{"type": "body", "parameters": [{"type": "text", "text": _one_line(p)} for p in _template_params(session, m)]}]}}
        m.attempts += 1
        try:
            res = post(f"{GRAPH_URL}/{settings.whatsapp_phone_id}/messages", {"Authorization": f"Bearer {settings.whatsapp_token}"}, payload)
            m.status, m.sent_at, m.error = "enviada", utcnow(), ""
            m.external_id = ((res.get("messages") or [{}])[0].get("id") or "")[:80]
            sent += 1
        except Exception as e:  # noqa: BLE001  (uma falha não pode travar as outras)
            m.error = str(e)[:200]
            if m.attempts >= MAX_ATTEMPTS:
                m.status = "falhou"
            failed += 1
    return {"sent": sent, "failed": failed}


# ------------------------------------------------------------------ painel: visão geral e mensagens
def overview(session: Session, merchant_id: int, settings) -> dict:
    prof = session.get(MerchantProfile, merchant_id)
    count = lambda *w: int(session.scalar(sa.select(sa.func.count(OutboundMessage.id)).where(OutboundMessage.merchant_id == merchant_id, *w)) or 0)
    return {
        "mode": "meta" if meta_ready(settings) else "manual",
        "meta_wanted": settings.whatsapp_mode == "meta", "meta_ready": meta_ready(settings),
        "support_phone": prof.whatsapp, "support_phone_pretty": phone_pretty(prof.whatsapp) if prof.whatsapp else "",
        "public_url": prof.public_url, "template_name": settings.whatsapp_template, "template_text": TEMPLATE_TEXT, "template_lang": settings.whatsapp_lang,
        "pending_purchase": count(OutboundMessage.kind == "compra", OutboundMessage.status == "pendente"),
        "failed_purchase": count(OutboundMessage.kind == "compra", OutboundMessage.status == "falhou"),
        "pending_promo": count(OutboundMessage.kind == "promocao", OutboundMessage.status == "pendente"),
        "contacts": int(session.scalar(sa.select(sa.func.count(MarketingContact.id)).where(MarketingContact.merchant_id == merchant_id, MarketingContact.opted_in.is_(True))) or 0),
        "promo_gap_days": PROMO_GAP_DAYS,
    }


def _msg_dict(m: OutboundMessage) -> dict:
    return {"id": m.id, "kind": m.kind, "campaign_id": m.campaign_id, "phone": m.phone, "phone_pretty": phone_pretty(m.phone), "name": m.name, "body": m.body,
            "status": m.status, "attempts": m.attempts, "error": m.error, "created_at": m.created_at.isoformat(), "sent_at": m.sent_at.isoformat() if m.sent_at else None}


def list_messages(session: Session, merchant_id: int, *, kind: str = "", status: str = "", campaign_id: int | None = None, limit: int = 100, offset: int = 0) -> dict:
    where = [OutboundMessage.merchant_id == merchant_id]
    if kind:
        where.append(OutboundMessage.kind == kind)
    if status:
        where.append(OutboundMessage.status == status)
    if campaign_id:
        where.append(OutboundMessage.campaign_id == campaign_id)
    total = int(session.scalar(sa.select(sa.func.count(OutboundMessage.id)).where(*where)) or 0)
    rows = session.scalars(sa.select(OutboundMessage).where(*where).order_by(OutboundMessage.id.desc()).limit(max(1, min(limit, 200))).offset(offset)).all()
    return {"items": [_msg_dict(m) for m in rows], "total": total}


def _own_message(session: Session, merchant_id: int, mid: int) -> OutboundMessage:
    m = session.get(OutboundMessage, mid)
    if m is None or m.merchant_id != merchant_id:
        raise NotFoundError("Mensagem não encontrada.")
    return m


def mark_message(session: Session, merchant_id: int, mid: int, status: str) -> dict:
    if status not in ("enviada", "ignorada", "pendente"):
        raise AppError("Situação inválida.", 422)
    m = _own_message(session, merchant_id, mid)
    if m.status == "ignorada" and m.kind == "promocao" and status != "ignorada" and not _is_opted_in(session, merchant_id, m.phone):
        raise AppError("Esse cliente pediu para não receber promoções.", 409)
    m.status = status
    m.sent_at = utcnow() if status == "enviada" else None
    m.error = ""
    if status == "enviada":
        m.attempts = max(m.attempts, 1)
    elif status == "pendente":
        m.attempts = 0  # tentar de novo começa a contagem do zero
    session.flush()
    return _msg_dict(m)


def _is_opted_in(session: Session, merchant_id: int, phone: str) -> bool:
    return bool(session.scalar(sa.select(MarketingContact.id).where(MarketingContact.merchant_id == merchant_id, MarketingContact.phone == phone, MarketingContact.opted_in.is_(True))))


# ------------------------------------------------------------------ painel: contatos
def _segments(session: Session, merchant_id: int) -> dict[str, str]:
    from ..reports import customers

    return {phone55(i["phone"]): i["segment"] for i in customers.listing(session, merchant_id, paginate=False)["items"]}


def list_contacts(session: Session, merchant_id: int, *, q: str = "", only_in: bool = False) -> dict:
    seg = _segments(session, merchant_id)
    rows = session.scalars(sa.select(MarketingContact).where(MarketingContact.merchant_id == merchant_id).order_by(MarketingContact.opted_in.desc(), MarketingContact.name)).all()
    needle, digs = q.strip().lower(), v.digits(q)
    out = []
    for c in rows:
        if only_in and not c.opted_in:
            continue
        if q and needle not in c.name.lower() and not (digs and digs in c.phone):
            continue
        out.append({"id": c.id, "name": c.name, "phone": c.phone, "phone_pretty": phone_pretty(c.phone), "opted_in": c.opted_in, "source": c.source, "segment": seg.get(c.phone, ""),
                    "opted_in_at": c.opted_in_at.isoformat() if c.opted_in_at else None, "opted_out_at": c.opted_out_at.isoformat() if c.opted_out_at else None})
    return {"items": out, "total": len(out), "opted_in": sum(1 for c in rows if c.opted_in)}


def add_contact(session: Session, merchant_id: int, name: str, phone: str) -> dict:
    d = v.digits(phone)
    d = d[2:] if d.startswith("55") and len(d) > 11 else d
    nm = v.clean_person(name)
    if len(nm) < 2:
        raise AppError("Informe o nome do cliente.", 422)
    if not v.valid_phone(d):
        raise AppError("WhatsApp inválido. Digite o DDD e o número, por exemplo (15) 99999-1234.", 422)
    c = set_consent(session, merchant_id, d, nm, True, "loja")
    return {"id": c.id}


def optout_contact(session: Session, merchant_id: int, cid: int) -> dict:
    c = session.get(MarketingContact, cid)
    if c is None or c.merchant_id != merchant_id:
        raise NotFoundError("Contato não encontrado.")
    set_consent(session, merchant_id, c.phone, "", False, c.source)
    return {"ok": True}


# ------------------------------------------------------------------ painel: promoções
def render_promo(body: str, name: str, store: str, link: str) -> str:
    out = body.replace("{nome}", first_name(name)).replace("{loja}", store).replace("{link}", link).strip()
    if "sair" not in out.lower():
        out += f"\n\n{OPT_OUT_LINE}"
    return out


def create_campaign(session: Session, merchant_id: int, title: str, body: str, segment: str = "todos") -> dict:
    title, body = v.clean_text(title, 80), (body or "").strip()
    if len(title) < 3:
        raise AppError("Dê um nome para a campanha (só para você se organizar).", 422)
    if len(body) < 10:
        raise AppError("Escreva a mensagem da promoção (pelo menos 10 letras).", 422)
    if len(body) > 900:
        raise AppError("A mensagem está grande demais. Deixe com até 900 letras.", 422)
    if segment not in SEGMENTS:
        raise AppError("Escolha para quem enviar.", 422)
    prof = session.get(MerchantProfile, merchant_id)
    link = (prof.public_url or "").rstrip("/")
    if "{link}" in body and not link:
        raise AppError("Preencha o endereço do site em Configurações antes de usar {link}.", 422)
    camp = PromoCampaign(merchant_id=merchant_id, title=title, body=body, segment=segment)
    session.add(camp)
    session.flush()
    seg = _segments(session, merchant_id) if segment != "todos" else {}
    cutoff = utcnow() - timedelta(days=PROMO_GAP_DAYS)
    recent = set(session.scalars(sa.select(OutboundMessage.phone).where(OutboundMessage.merchant_id == merchant_id, OutboundMessage.kind == "promocao",
                                                                         OutboundMessage.status == "enviada", OutboundMessage.sent_at >= cutoff)))
    made = skipped_recent = skipped_segment = 0
    for c in session.scalars(sa.select(MarketingContact).where(MarketingContact.merchant_id == merchant_id, MarketingContact.opted_in.is_(True)).order_by(MarketingContact.id)):
        if segment != "todos" and seg.get(c.phone) != segment:
            skipped_segment += 1
            continue
        if c.phone in recent:
            skipped_recent += 1
            continue
        session.add(OutboundMessage(merchant_id=merchant_id, kind="promocao", dedupe_key=f"p{camp.id}:{c.phone}", campaign_id=camp.id, phone=c.phone, name=c.name, body=render_promo(body, c.name, prof.store_name or "loja", link)))
        made += 1
    session.flush()
    return {"id": camp.id, "recipients": made, "skipped_recent": skipped_recent, "skipped_segment": skipped_segment}


def list_campaigns(session: Session, merchant_id: int) -> list[dict]:
    rows = session.scalars(sa.select(PromoCampaign).where(PromoCampaign.merchant_id == merchant_id).order_by(PromoCampaign.id.desc()).limit(50)).all()
    out = []
    for c in rows:
        n = dict(session.execute(sa.select(OutboundMessage.status, sa.func.count()).where(OutboundMessage.campaign_id == c.id).group_by(OutboundMessage.status)).all())
        out.append({"id": c.id, "title": c.title, "body": c.body, "segment": c.segment, "created_at": c.created_at.isoformat(),
                    "total": sum(n.values()), "sent": n.get("enviada", 0), "pending": n.get("pendente", 0), "ignored": n.get("ignorada", 0)})
    return out


def delete_campaign(session: Session, merchant_id: int, cid: int) -> dict:
    """Só apaga campanha que ainda não enviou nada (o histórico de envio fica guardado)."""
    c = session.get(PromoCampaign, cid)
    if c is None or c.merchant_id != merchant_id:
        raise NotFoundError("Campanha não encontrada.")
    if session.scalar(sa.select(sa.func.count(OutboundMessage.id)).where(OutboundMessage.campaign_id == cid, OutboundMessage.status == "enviada")):
        raise AppError("Essa campanha já enviou mensagens, então fica guardada no histórico.", 409)
    session.execute(sa.delete(OutboundMessage).where(OutboundMessage.campaign_id == cid))
    session.delete(c)
    session.flush()
    return {"ok": True}


# ------------------------------------------------------------------ perguntas frequentes
def default_faq(session: Session, merchant_id: int) -> list[dict]:
    """Perguntas sugeridas a partir dos dados da loja. Aparecem enquanto a loja não cadastrar as suas."""
    from ..orders.service import REGRET_DAYS

    p = session.get(MerchantProfile, merchant_id)
    reais = lambda c: f"R$ {c / 100:.2f}".replace(".", ",")
    ship = "A entrega é gratuita." if p.delivery_fee_cents == 0 else f"A taxa de entrega é {reais(p.delivery_fee_cents)}."
    where = f" Entregamos só em {p.city}." if p.delivery_city_only and p.city else ""
    eta = (p.delivery_eta.strip().rstrip(".") + ".") if p.delivery_eta.strip() else "O prazo aparece na confirmação do pedido."
    items = [
        ("Como faço para comprar?", "Escolha as peças, coloque na sacola e informe seu nome, WhatsApp e endereço. Não precisa criar conta nem senha."),
        ("Como acompanho meu pedido?", "Depois da compra você recebe uma mensagem no WhatsApp com um link. Todas as atualizações (pagamento, separação, saída para entrega) aparecem nesse link."),
        ("Como é o pagamento?", "O pagamento é por Pix. Depois de pagar, toque em “Já fiz o pagamento” na página do pedido e a loja confirma." + (f" Se o Pix não for pago em {p.reserve_hours} horas, as peças voltam para o estoque." if p.reserve_hours else "")),
        ("Qual o prazo e o valor da entrega?", f"{eta} {ship}{where}"),
    ]
    if p.pickup_enabled:
        items.append(("Posso retirar na loja?", f"Pode. Escolha “Retirar na loja” ao finalizar" + (f". Endereço: {p.pickup_address}." if p.pickup_address else ".")))
    items += [
        ("Posso trocar ou devolver?", f"Pode, em até {REGRET_DAYS} dias depois de receber, com a peça sem uso e com etiqueta. Peça pela página do seu pedido ou fale com a loja no WhatsApp."),
        ("Como falo com a loja?", "Pelo WhatsApp que aparece nesta página. " + (f"Atendemos {p.hours}." if p.hours else "")),
    ]
    return [{"question": q, "answer": a.strip(), "active": True} for q, a in items]


def faq_items(session: Session, merchant_id: int, *, only_active: bool = True) -> tuple[list[dict], bool]:
    """Devolve (perguntas, são_sugestões). Com perguntas cadastradas, usa só elas."""
    rows = session.scalars(sa.select(FaqItem).where(FaqItem.merchant_id == merchant_id).order_by(FaqItem.position, FaqItem.id)).all()
    if not rows:
        return default_faq(session, merchant_id), True
    return [{"question": r.question, "answer": r.answer, "active": r.active} for r in rows if r.active or not only_active], False


def save_faq(session: Session, merchant_id: int, items: list[dict]) -> dict:
    clean = []
    for it in items:
        q, a = v.clean_text(it.get("question"), 160), (it.get("answer") or "").strip()[:1200]
        if not q and not a:
            continue
        if len(q) < 3 or len(a) < 3:
            raise AppError("Cada pergunta precisa de um título e de uma resposta.", 422)
        clean.append((q, a, bool(it.get("active", True))))
    if len(clean) > 30:
        raise AppError("Use no máximo 30 perguntas.", 422)
    session.execute(sa.delete(FaqItem).where(FaqItem.merchant_id == merchant_id))
    for i, (q, a, act) in enumerate(clean):
        session.add(FaqItem(merchant_id=merchant_id, position=i, question=q, answer=a, active=act))
    session.flush()
    return {"saved": len(clean)}


def public_faq(session: Session, merchant_id: int) -> dict:
    items, _ = faq_items(session, merchant_id)
    prof = merchants.profile_dict(session, merchant_id, admin=False)
    return {"items": [{"question": i["question"], "answer": i["answer"]} for i in items],
            "contact": {"store_name": prof["store_name"], "whatsapp": prof["whatsapp"], "instagram": prof["instagram"], "hours": prof["hours"], "email": prof["seller"]["email"], "address": prof["seller"]["address"], "city": prof["city"]}}


def send_pending_now(engine, settings) -> None:
    """Logo depois da compra: tenta enviar o WhatsApp sem fazer o cliente esperar. Nunca levanta erro."""
    if not meta_ready(settings):
        return
    try:
        with Session(engine) as s:
            send_pending(s, settings)
            s.commit()
    except Exception:  # noqa: BLE001  (a tarefa agendada tenta de novo)
        pass
