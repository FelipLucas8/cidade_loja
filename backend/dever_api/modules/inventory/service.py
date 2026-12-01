"""Regras do estoque: entrada com divisão por canal, reserva, venda, devolução e remanejamento.

Cada função recebe a Session e NÃO faz commit: quem chama (um caso de uso) decide a transação.
Todas as mudanças de quantidade usam UPDATE condicional, que o banco executa de forma atômica,
então duas vendas simultâneas nunca vendem a mesma última peça (funciona igual em SQL Server,
PostgreSQL e SQLite, sem travas especiais).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import sqlalchemy as sa
from sqlalchemy.orm import Session

from ...core.db import utcnow
from ..merchants.models import Channel
from ..system.service import emit
from .models import AllocationDefault, AllocationOverride, StockBucket, StockMovement, StockReservation

PHYSICAL = "store"  # canal do balcão da loja física
ONLINE = "online"  # canal do e-commerce da plataforma


class InventoryError(Exception):
    pass


class InsufficientStock(InventoryError):
    pass


class NotFound(InventoryError):
    pass


def _channel(session: Session, code: str) -> Channel:
    ch = session.scalar(sa.select(Channel).where(Channel.code == code))
    if ch is None:
        raise NotFound(f"Canal '{code}' não existe.")
    return ch


def _online_channels(session: Session) -> list[Channel]:
    return list(session.scalars(sa.select(Channel).where(Channel.kind == "online", Channel.active.is_(True)).order_by(Channel.id)))


def get_bucket(session: Session, merchant_id: int, variant_id: int, location_id: int, channel_id: int, *, create: bool = True) -> StockBucket | None:
    q = sa.select(StockBucket).where(
        StockBucket.merchant_id == merchant_id,
        StockBucket.variant_id == variant_id,
        StockBucket.location_id == location_id,
        StockBucket.channel_id == channel_id,
    )
    b = session.scalar(q)
    if b is None and create:
        b = StockBucket(merchant_id=merchant_id, variant_id=variant_id, location_id=location_id, channel_id=channel_id)
        session.add(b)
        session.flush()  # a chave estrangeira composta garante que SKU e lugar são da mesma loja
    return b


def _rule(session: Session, merchant_id: int, variant_id: int, channel_id: int):
    """Exceção do SKU, senão padrão da loja, senão 'none'. Devolve (modo, percent_bp, fixed_qty, safety_qty)."""
    o = session.scalar(sa.select(AllocationOverride).where(AllocationOverride.variant_id == variant_id, AllocationOverride.channel_id == channel_id, AllocationOverride.merchant_id == merchant_id))
    r = o or session.get(AllocationDefault, (merchant_id, channel_id))
    return (r.mode, r.percent_bp, r.fixed_qty, r.safety_qty) if r else ("none", 0, 0, 0)


def _move(session: Session, bucket: StockBucket, delta: int, reason: str, *, group_id: str = "", ref_type: str = "", ref_id="", unit_cost_cents: int | None = None, unit_price_cents: int | None = None, actor_user_id: int | None = None, note: str = "", idempotency_key: str | None = None) -> StockMovement | None:
    """Muda o on_hand do balde e grava o movimento. Recusa se faltar peça ou se ficar abaixo do reservado."""
    key = idempotency_key or uuid.uuid4().hex
    dup = session.scalar(sa.select(StockMovement).where(StockMovement.merchant_id == bucket.merchant_id, StockMovement.idempotency_key == key))
    if dup is not None:
        return dup  # mesmo pedido repetido: não faz de novo
    res = session.execute(
        sa.update(StockBucket)
        .where(StockBucket.id == bucket.id, StockBucket.on_hand + delta >= StockBucket.reserved)
        .values(on_hand=StockBucket.on_hand + delta, version=StockBucket.version + 1)
        .execution_options(synchronize_session=False)
    )
    if res.rowcount != 1:
        raise InsufficientStock("Não há peças livres suficientes neste estoque.")
    mv = StockMovement(
        merchant_id=bucket.merchant_id, variant_id=bucket.variant_id, location_id=bucket.location_id, channel_id=bucket.channel_id,
        delta=delta, reason=reason, ref_type=ref_type, ref_id=str(ref_id), group_id=group_id, unit_cost_cents=unit_cost_cents,
        unit_price_cents=unit_price_cents, actor_user_id=actor_user_id, note=note[:200], idempotency_key=key,
    )
    session.add(mv)
    session.flush()
    session.refresh(bucket)
    emit(session, merchant_id=bucket.merchant_id, aggregate_type="stock", aggregate_id=bucket.variant_id, event_type="stock.changed",
         payload={"variant_id": bucket.variant_id, "location_id": bucket.location_id, "channel_id": bucket.channel_id, "delta": delta, "reason": reason, "on_hand": bucket.on_hand, "reserved": bucket.reserved})
    return mv


def available(session: Session, merchant_id: int, variant_id: int, channel_code: str) -> int:
    """Peças que o canal pode vender agora: soma de (on_hand - reserved) em todos os lugares."""
    ch = _channel(session, channel_code)
    total = session.scalar(
        sa.select(sa.func.coalesce(sa.func.sum(StockBucket.on_hand - StockBucket.reserved), 0)).where(
            StockBucket.merchant_id == merchant_id, StockBucket.variant_id == variant_id, StockBucket.channel_id == ch.id
        )
    )
    return int(total or 0)


def on_hand_total(session: Session, merchant_id: int, variant_id: int) -> int:
    """Estoque real do SKU: soma de todos os baldes. É o número que o comerciante confere na prateleira."""
    return int(session.scalar(sa.select(sa.func.coalesce(sa.func.sum(StockBucket.on_hand), 0)).where(StockBucket.merchant_id == merchant_id, StockBucket.variant_id == variant_id)) or 0)


# ------------------------------------------------------------------ entrada de mercadoria
def receive(session: Session, merchant_id: int, variant_id: int, location_id: int, qty: int, *, reason: str = "purchase", unit_cost_cents: int | None = None, actor_user_id: int | None = None, idempotency_key: str | None = None, ref_type: str = "", ref_id="", note: str = "") -> dict[str, int]:
    """Dá entrada em `qty` peças e divide entre balcão e canais online conforme as regras.

    Só as peças NOVAS são divididas. O que já estava no balcão fica lá (as vendas do balcão não
    puxam peça de volta do online). Para rebalancear o que já existe, use rebalance_to_target.
    Devolve quantas peças foram para cada canal.
    """
    if qty <= 0:
        raise InventoryError("A quantidade de entrada precisa ser maior que zero.")
    group = uuid.uuid4().hex
    base = idempotency_key or group
    store_ch = _channel(session, PHYSICAL)
    store = get_bucket(session, merchant_id, variant_id, location_id, store_ch.id)
    remaining, store_after = qty, store.on_hand + qty
    shares: dict[str, int] = {}
    for ch in _online_channels(session):
        mode, bp, fixed, safety = _rule(session, merchant_id, variant_id, ch.id)
        online = get_bucket(session, merchant_id, variant_id, location_id, ch.id)
        allowed = max(0, store_after - safety)  # o balcão nunca fica abaixo da reserva de segurança
        if mode == "percent":
            want = qty * bp // 10000
        elif mode == "fixed":
            want = max(0, fixed - online.on_hand)
        elif mode == "all":
            want = remaining
        else:
            want = 0
        share = max(0, min(want, remaining, allowed))
        shares[ch.code] = share
        if share:
            _move(session, online, share, reason, group_id=group, ref_type=ref_type, ref_id=ref_id, unit_cost_cents=unit_cost_cents, actor_user_id=actor_user_id, note=note, idempotency_key=f"{base}:{ch.code}")
            remaining -= share
            store_after -= share
    if remaining:
        _move(session, store, remaining, reason, group_id=group, ref_type=ref_type, ref_id=ref_id, unit_cost_cents=unit_cost_cents, actor_user_id=actor_user_id, note=note, idempotency_key=f"{base}:{PHYSICAL}")
    shares[PHYSICAL] = remaining
    return shares


def adjust(session: Session, merchant_id: int, variant_id: int, location_id: int, channel_code: str, delta: int, *, reason: str = "adjustment", actor_user_id: int | None = None, note: str = "", idempotency_key: str | None = None, unit_cost_cents: int | None = None, unit_price_cents: int | None = None, ref_type: str = "", ref_id="") -> StockMovement | None:
    """Correção direta em um balde (contagem, quebra, achado). Positivo entra, negativo sai."""
    if delta == 0:
        raise InventoryError("O ajuste não pode ser zero.")
    ch = _channel(session, channel_code)
    b = get_bucket(session, merchant_id, variant_id, location_id, ch.id)
    return _move(session, b, delta, reason, actor_user_id=actor_user_id, note=note, idempotency_key=idempotency_key, unit_cost_cents=unit_cost_cents, unit_price_cents=unit_price_cents, ref_type=ref_type, ref_id=ref_id)


def give_back(session: Session, merchant_id: int, variant_id: int, location_id: int, channel_code: str, qty: int, *, ref_type: str = "", ref_id="", actor_user_id: int | None = None, idempotency_key: str | None = None, unit_cost_cents: int | None = None, unit_price_cents: int | None = None, note: str = "") -> StockMovement | None:
    """Peça devolvida volta para o balde do canal em que foi vendida."""
    if qty <= 0:
        raise InventoryError("A quantidade devolvida precisa ser maior que zero.")
    ch = _channel(session, channel_code)
    b = get_bucket(session, merchant_id, variant_id, location_id, ch.id)
    return _move(session, b, qty, "return", ref_type=ref_type, ref_id=ref_id, actor_user_id=actor_user_id, idempotency_key=idempotency_key, unit_cost_cents=unit_cost_cents, unit_price_cents=unit_price_cents, note=note)


# ------------------------------------------------------------------ remanejamento
def reallocate(session: Session, merchant_id: int, variant_id: int, location_id: int, from_channel: str, to_channel: str, qty: int, *, actor_user_id: int | None = None, note: str = "") -> int:
    """Move peças livres de um canal para outro. A soma dos baldes não muda."""
    if qty <= 0 or from_channel == to_channel:
        return 0
    src = get_bucket(session, merchant_id, variant_id, location_id, _channel(session, from_channel).id)
    dst = get_bucket(session, merchant_id, variant_id, location_id, _channel(session, to_channel).id)
    group = uuid.uuid4().hex
    _move(session, src, -qty, "reallocation", group_id=group, actor_user_id=actor_user_id, note=note)
    _move(session, dst, qty, "reallocation", group_id=group, actor_user_id=actor_user_id, note=note)
    return qty


def rebalance_to_target(session: Session, merchant_id: int, variant_id: int, location_id: int, channel_code: str = ONLINE, *, actor_user_id: int | None = None) -> int:
    """Ajusta o balde do canal ao que a regra manda, sobre o estoque total do lugar. Devolve o quanto moveu (+ para o canal)."""
    ch = _channel(session, channel_code)
    store = get_bucket(session, merchant_id, variant_id, location_id, _channel(session, PHYSICAL).id)
    dst = get_bucket(session, merchant_id, variant_id, location_id, ch.id)
    mode, bp, fixed, safety = _rule(session, merchant_id, variant_id, ch.id)
    total = store.on_hand + dst.on_hand
    base = max(0, total - safety)
    target = {"percent": base * bp // 10000, "fixed": min(fixed, base), "all": base}.get(mode, 0)
    delta = target - dst.on_hand
    if delta > 0:
        delta = min(delta, max(0, store.on_hand - max(safety, store.reserved)))
        return reallocate(session, merchant_id, variant_id, location_id, PHYSICAL, channel_code, delta, actor_user_id=actor_user_id, note="rebalanceamento") if delta else 0
    if delta < 0:
        back = min(-delta, dst.on_hand - dst.reserved)
        if back > 0:
            reallocate(session, merchant_id, variant_id, location_id, channel_code, PHYSICAL, back, actor_user_id=actor_user_id, note="rebalanceamento")
            return -back
    return 0


# ------------------------------------------------------------------ reserva e venda
def reserve(session: Session, merchant_id: int, variant_id: int, channel_code: str, qty: int, *, ref_type: str = "", ref_id="", ttl: timedelta | None = None, now: datetime | None = None) -> StockReservation:
    """Segura `qty` peças do canal para um pedido. Falha se o canal não tem peças livres suficientes."""
    if qty <= 0:
        raise InventoryError("A quantidade reservada precisa ser maior que zero.")
    ch = _channel(session, channel_code)
    now = now or utcnow()
    buckets = session.scalars(
        sa.select(StockBucket)
        .where(StockBucket.merchant_id == merchant_id, StockBucket.variant_id == variant_id, StockBucket.channel_id == ch.id, StockBucket.on_hand - StockBucket.reserved >= qty)
        .order_by((StockBucket.on_hand - StockBucket.reserved).desc(), StockBucket.id)
    ).all()
    for b in buckets:
        res = session.execute(
            sa.update(StockBucket)
            .where(StockBucket.id == b.id, StockBucket.on_hand - StockBucket.reserved >= qty)
            .values(reserved=StockBucket.reserved + qty, version=StockBucket.version + 1)
            .execution_options(synchronize_session=False)
        )
        if res.rowcount == 1:
            r = StockReservation(merchant_id=merchant_id, bucket_id=b.id, qty=qty, ref_type=ref_type, ref_id=str(ref_id), expires_at=(now + ttl) if ttl else None)
            session.add(r)
            session.flush()
            session.refresh(b)
            emit(session, merchant_id=merchant_id, aggregate_type="stock", aggregate_id=variant_id, event_type="stock.reserved", payload={"variant_id": variant_id, "channel": channel_code, "qty": qty, "reservation_id": r.id})
            return r
    raise InsufficientStock("Não há peças livres suficientes neste canal.")


def _resolve(session: Session, reservation_id: int, *, sell: bool, status: str, now: datetime | None = None, unit_price_cents: int | None = None, unit_cost_cents: int | None = None) -> StockReservation:
    r = session.get(StockReservation, reservation_id)
    if r is None:
        raise NotFound("Reserva não encontrada.")
    if r.status != "active":
        raise InventoryError(f"A reserva já está {r.status}.")
    values = {"reserved": StockBucket.reserved - r.qty, "version": StockBucket.version + 1}
    cond = [StockBucket.id == r.bucket_id, StockBucket.reserved >= r.qty]
    if sell:
        values["on_hand"] = StockBucket.on_hand - r.qty
        cond.append(StockBucket.on_hand >= r.qty)
    res = session.execute(sa.update(StockBucket).where(*cond).values(**values).execution_options(synchronize_session=False))
    if res.rowcount != 1:
        raise InventoryError("Estoque inconsistente ao resolver a reserva.")
    b = session.get(StockBucket, r.bucket_id)
    session.refresh(b)
    if sell:
        session.add(StockMovement(merchant_id=r.merchant_id, variant_id=b.variant_id, location_id=b.location_id, channel_id=b.channel_id, delta=-r.qty, reason="sale", ref_type="reservation", ref_id=str(r.id), unit_price_cents=unit_price_cents, unit_cost_cents=unit_cost_cents, idempotency_key=f"reservation:{r.id}:sale"))
    r.status, r.resolved_at = status, now or utcnow()
    session.flush()
    emit(session, merchant_id=r.merchant_id, aggregate_type="stock", aggregate_id=b.variant_id, event_type="stock.sold" if sell else "stock.released", payload={"variant_id": b.variant_id, "channel_id": b.channel_id, "qty": r.qty, "reservation_id": r.id})
    return r


def commit_reservation(session: Session, reservation_id: int, *, now: datetime | None = None, unit_price_cents: int | None = None, unit_cost_cents: int | None = None) -> StockReservation:
    """Pagamento confirmado: a peça sai do estoque de verdade (e o preço da hora fica no livro-razão)."""
    return _resolve(session, reservation_id, sell=True, status="committed", now=now, unit_price_cents=unit_price_cents, unit_cost_cents=unit_cost_cents)


def release_reservation(session: Session, reservation_id: int, *, now: datetime | None = None) -> StockReservation:
    """Pedido cancelado antes de pagar: a peça volta a ficar livre."""
    return _resolve(session, reservation_id, sell=False, status="released", now=now)


def expire_due(session: Session, *, now: datetime | None = None, batch: int = 200) -> int:
    """Libera reservas vencidas. Chamar de tempos em tempos (tarefa agendada)."""
    now = now or utcnow()
    ids = session.scalars(sa.select(StockReservation.id).where(StockReservation.status == "active", StockReservation.expires_at.is_not(None), StockReservation.expires_at <= now).limit(batch)).all()
    for rid in ids:
        _resolve(session, rid, sell=False, status="expired", now=now)
    return len(ids)


# ------------------------------------------------------------------ conferência
def reconcile(session: Session, merchant_id: int, variant_id: int | None = None) -> list[dict]:
    """Compara o on_hand de cada balde com a soma do livro-razão. Lista vazia = tudo certo."""
    sums = (
        sa.select(StockMovement.variant_id, StockMovement.location_id, StockMovement.channel_id, sa.func.sum(StockMovement.delta).label("ledger"))
        .where(StockMovement.merchant_id == merchant_id)
        .group_by(StockMovement.variant_id, StockMovement.location_id, StockMovement.channel_id)
        .subquery()
    )
    q = (
        sa.select(StockBucket.id, StockBucket.variant_id, StockBucket.location_id, StockBucket.channel_id, StockBucket.on_hand, sa.func.coalesce(sums.c.ledger, 0))
        .outerjoin(sums, sa.and_(sums.c.variant_id == StockBucket.variant_id, sums.c.location_id == StockBucket.location_id, sums.c.channel_id == StockBucket.channel_id))
        .where(StockBucket.merchant_id == merchant_id)
    )
    if variant_id is not None:
        q = q.where(StockBucket.variant_id == variant_id)
    return [dict(bucket_id=r[0], variant_id=r[1], location_id=r[2], channel_id=r[3], on_hand=r[4], ledger=int(r[5])) for r in session.execute(q) if r[4] != int(r[5])]


# ------------------------------------------------------------------ venda no balcão
def sell_counter(session: Session, merchant_id: int, variant_id: int, location_id: int, qty: int, *, unit_price_cents: int, unit_cost_cents: int, actor_user_id: int | None = None, note: str = "", idempotency_key: str | None = None) -> StockMovement | None:
    """Venda feita no balcão (ou pelo WhatsApp): tira do balde 'store' e guarda o preço e o custo da hora.

    Se o balcão não tem peças livres mas o balde online tem, a peça é a mesma que está na prateleira:
    primeiro remaneja do online para o balcão (fica no livro-razão) e depois vende.
    """
    if qty <= 0:
        raise InventoryError("A quantidade vendida precisa ser maior que zero.")
    store = get_bucket(session, merchant_id, variant_id, location_id, _channel(session, PHYSICAL).id)
    short = qty - max(0, store.on_hand - store.reserved)
    if short > 0:
        free_online = 0
        buckets = []
        for ch in _online_channels(session):
            b = get_bucket(session, merchant_id, variant_id, location_id, ch.id, create=False)
            if b is not None and b.on_hand - b.reserved > 0:
                buckets.append((ch, b.on_hand - b.reserved))
                free_online += b.on_hand - b.reserved
        if free_online < short:
            raise InsufficientStock("Não há peças livres suficientes para essa venda.")
        for ch, free in buckets:
            take = min(short, free)
            reallocate(session, merchant_id, variant_id, location_id, ch.code, PHYSICAL, take, actor_user_id=actor_user_id, note="venda no balcão")
            short -= take
            if short <= 0:
                break
    return _move(session, store, -qty, "sale", ref_type="counter", unit_cost_cents=unit_cost_cents, unit_price_cents=unit_price_cents, actor_user_id=actor_user_id, note=note, idempotency_key=idempotency_key)


# ------------------------------------------------------------------ consultas para telas
def levels(session: Session, merchant_id: int | None, variant_ids: list[int] | None = None) -> dict[int, dict[str, dict[str, int]]]:
    """Estoque por SKU e por canal: {variant_id: {'store': {'on_hand': 3, 'reserved': 0}, 'online': {...}}}."""
    q = (
        sa.select(StockBucket.variant_id, Channel.code, sa.func.sum(StockBucket.on_hand), sa.func.sum(StockBucket.reserved))
        .join(Channel, Channel.id == StockBucket.channel_id)
        .group_by(StockBucket.variant_id, Channel.code)
    )
    if merchant_id is not None:
        q = q.where(StockBucket.merchant_id == merchant_id)
    if variant_ids is not None:
        if not variant_ids:
            return {}
        q = q.where(StockBucket.variant_id.in_(variant_ids))
    out: dict[int, dict[str, dict[str, int]]] = {}
    for vid, code, on_hand, reserved in session.execute(q):
        out.setdefault(vid, {})[code] = {"on_hand": int(on_hand or 0), "reserved": int(reserved or 0)}
    return out


def level_of(levels_map: dict, variant_id: int, channel: str) -> tuple[int, int]:
    d = levels_map.get(variant_id, {}).get(channel, {"on_hand": 0, "reserved": 0})
    return d["on_hand"], d["reserved"]
