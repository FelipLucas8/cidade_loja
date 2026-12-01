"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { brl, cap, dt, phoneFmt } from "@/lib/format";
import { STATUS_NAMES, type Order, type Tracking } from "@/lib/types";

const versionOf = (t: Tracking) => t.orders.map((o) => o.status).join(":") + ":" + t.orders.reduce((n, o) => n + o.events.length, 0);

function OrderBlock({ o, t, token, reload }: { o: Order; t: Tracking; token: string; reload: () => void }) {
  const s = t.store;
  const [reason, setReason] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const cur = Math.max(0, o.steps.indexOf(o.status));
  const bad = o.status === "cancelado" || o.status === "devolvido";

  async function askReturn(e: React.FormEvent) {
    e.preventDefault();
    if (!confirm("Enviar o pedido de devolução para a loja?")) return;
    setBusy(true); setMsg("");
    try { await api(`/public/orders/${token}/return`, { json: { order_no: o.order_no, reason } }); reload(); }
    catch (ex) { setMsg((ex as Error).message); }
    setBusy(false);
  }
  return (
    <>
      {!bad && (o.eta || o.courier || o.note) && (
        <section className="deliverybox" aria-label="Dados da entrega">
          <h2>{o.delivery === "entrega" ? "Previsão de entrega" : "Retirada"}</h2>
          {o.eta && o.status !== "entregue" && <p className="eta">{cap(o.eta)}</p>}
          {o.courier && o.delivery === "entrega" && <p className="muted">Quem leva: <b>{o.courier.split(" ")[0]}</b></p>}
          {o.note && <p className="note">{o.note}</p>}
        </section>
      )}
      {!bad ? (
        <>
          <ol className="timeline">
            {o.steps.map((st, i) => (
              <li key={st} className={i < cur || o.status === "entregue" ? "done" : i === cur ? "now" : ""}>
                <span className="tdot" />
                <span className="tx">
                  <span>{st === "entregue" && o.delivery === "retirada" ? "Retirado" : STATUS_NAMES[st]}</span>
                  {st === "aguardando_pagamento" ? <small>Pedido feito {dt(o.created_at)}</small> : o.done_at[st] ? <small>{dt(o.done_at[st])}</small> : null}
                </span>
              </li>
            ))}
          </ol>
          {o.events.length > 1 && (
            <details className="hist">
              <summary>Ver todas as atualizações</summary>
              <ul>
                {[...o.events].reverse().filter((e) => e.note || e.actor !== "cliente").map((e, i) => <li key={i}><b>{dt(e.at)}</b> {e.note || e.status_name}</li>)}
              </ul>
            </details>
          )}
        </>
      ) : null}
      <section className="orderbox">
        <h2>Seu pedido{t.orders.length > 1 ? ` #${o.order_no}` : ""}</h2>
        <ul className="lines compact">
          {o.items.map((i) => (
            <li key={i.id}>
              {i.photo && <img src={i.photo} alt={i.name} />}
              <div className="li"><b>{i.name}</b><span className="muted">{i.option_name}: <b>{i.label}</b> · {i.qty} un</span></div>
              <b className="lt2">{brl(i.qty * i.unit_price_cents)}</b>
            </li>
          ))}
        </ul>
        {t.orders.length === 1 ? (
          <div className="sumbox flat">
            <div><span>Peças</span><b>{brl(t.subtotal_cents)}</b></div>
            <div><span>Entrega</span><b>{brl(t.shipping_cents)}</b></div>
            <div className="tot"><span>Total</span><b>{brl(t.total_cents)}</b></div>
          </div>
        ) : (
          <div className="sumbox flat"><div><span>Peças deste pedido</span><b>{brl(o.subtotal_cents)}</b></div></div>
        )}
        <p className="muted small">
          {o.delivery === "entrega" ? <>Entrega em {t.address.neighborhood}{s.city ? `, ${s.city}` : ""}.</> : <>Retirada na loja{s.pickup_address ? `: ${s.pickup_address}` : ""}.</>}
        </p>
      </section>
      {o.invoice && (
        <section className="orderbox" aria-label="Nota fiscal">
          <h2>Nota fiscal</h2>
          <p style={{ margin: "0 0 6px" }}>Nota fiscal nº <b>{o.invoice.number}</b> emitida.</p>
          {o.invoice.key && <p className="muted small" style={{ margin: 0, overflowWrap: "anywhere" }}>Chave de acesso: {o.invoice.key.replace(/(\d{4})(?=\d)/g, "$1 ")}<br />Você pode conferir a nota no portal nacional da NF-e (nfe.fazenda.gov.br).</p>}
        </section>
      )}
      <section className="helpbox" aria-label="Ajuda e devolução">
        <h2>Precisa de ajuda?</h2>
        {o.return_requested ? (
          <p className="notice" style={{ margin: 0 }}>Você pediu a devolução. A loja vai falar com você pelo WhatsApp.</p>
        ) : o.can_return ? (
          <details>
            <summary>Quero devolver este pedido</summary>
            <form onSubmit={askReturn} style={{ marginTop: 12 }}>
              <p style={{ margin: "0 0 8px" }}>Você tem {t.regret_days} dias depois de receber para desistir, sem precisar explicar. Se quiser, conte o motivo:</p>
              <label className="sr" htmlFor={`rs${o.id}`}>Motivo (opcional)</label>
              <textarea id={`rs${o.id}`} value={reason} onChange={(e) => setReason(e.target.value)} maxLength={300} placeholder="Motivo (opcional)" />
              {msg && <p className="err" role="alert">{msg}</p>}
              <button className={`btn line${busy ? " is-busy" : ""}`} type="submit" style={{ marginTop: 10 }}>Pedir devolução</button>
            </form>
          </details>
        ) : o.return_blocked_reason ? (
          <p className="muted small" style={{ margin: 0 }}>{o.return_blocked_reason}</p>
        ) : null}
      </section>
    </>
  );
}

function PromoOptIn({ token, store, initial }: { token: string; store: string; initial: boolean }) {
  const [on, setOn] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  async function toggle() {
    setBusy(true); setErr("");
    try { await api(`/public/orders/${token}/marketing`, { json: { opt_in: !on } }); setOn(!on); }
    catch (ex) { setErr((ex as Error).message); }
    setBusy(false);
  }
  return (
    <section className="optbox" aria-label="Promoções no WhatsApp">
      <h2>Promoções no WhatsApp</h2>
      {on ? <p><span className="done">Você vai receber as novidades da {store}.</span> Pode sair quando quiser.</p> : <p>Quer saber primeiro das promoções e novidades da {store}? É opcional e você pode sair quando quiser.</p>}
      {err && <p className="err" role="alert">{err}</p>}
      <button className={`btn line${busy ? " is-busy" : ""}`} type="button" onClick={toggle}>{on ? "Parar de receber promoções" : "Quero receber promoções"}</button>
    </section>
  );
}

export function OrderView({ token }: { token: string }) {
  const [t, setT] = useState<Tracking | null>(null);
  const [err, setErr] = useState("");
  const [notFound, setNotFound] = useState(false);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const ver = useRef("");

  const awaiting = useRef(false);  // enquanto o Pix não chega, olhamos de 5 em 5 segundos (a confirmação pode ser automática)
  const ticks = useRef(0);
  const load = useCallback(async () => {
    try {
      const d = await api<Tracking>(`/public/orders/${token}`);
      ver.current = versionOf(d);
      awaiting.current = d.orders.some((o) => o.status === "aguardando_pagamento");
      setT(d); setErr("");
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) setNotFound(true);
      else setErr((e as Error).message);
    }
  }, [token]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    const tick = async () => {
      if (document.hidden) return;
      ticks.current += 1;
      if (!awaiting.current && ticks.current % 6 !== 0) return;  // depois de pago, volta ao ritmo de 30 segundos
      try {
        const d = await api<{ v: string }>(`/public/orders/${token}/state`);
        if (ver.current && d.v !== ver.current) load();
      } catch {}
    };
    const id = setInterval(tick, 5000);
    document.addEventListener("visibilitychange", tick);
    return () => { clearInterval(id); document.removeEventListener("visibilitychange", tick); };
  }, [token, load]);

  if (notFound) return <div className="w empty"><h1>Não encontramos esse pedido.</h1><p>Confira se o link está completo, ou fale com a loja.</p><p><a className="btn" href="/">Ver a loja</a></p></div>;
  if (err && !t) return <div className="w empty"><h1>{err}</h1><p><button className="btn" onClick={load}>Tentar de novo</button></p></div>;
  if (!t) return <div className="w narrow"><div className="empty">Carregando seu pedido…</div></div>;

  const s = t.store;
  const waiting = t.orders.some((o) => o.status === "aguardando_pagamento");
  const reported = t.orders.some((o) => o.status === "aguardando_pagamento" && o.paid_reported);
  const total = t.total_cents;  // um Pix só para a compra toda (peças + entrega)
  const first = t.customer.name.split(" ")[0];
  const nos = t.orders.map((o) => o.order_no).join(", ");
  const allBad = t.orders.every((o) => o.status === "cancelado" || o.status === "devolvido");

  async function paid() {
    setBusy(true);
    try { await api(`/public/orders/${token}/paid`, { method: "POST" }); await load(); } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  }
  async function copy() {
    try { await navigator.clipboard.writeText(t!.pix.code); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch {}
  }

  return (
    <div className="w narrow">
      <h1 className="ptitle">Pedido #{nos}</h1>
      <p className="statusline">
        {t.orders.length === 1 && <span className={`chip ${["cancelado", "devolvido"].includes(t.orders[0].status) ? "bad" : t.orders[0].status === "aguardando_pagamento" ? "" : "ok"}`}>{t.orders[0].status_name}</span>}{" "}
        <span className="muted">Olá, {first}!</span>
      </p>
      {err && <p className="notice bad" role="alert">{err}</p>}
      <p className="notice keep">Guarde este link. Toda atualização do seu pedido (pagamento, separação e entrega) aparece aqui.</p>
      {waiting && (
        <section className="pixbox">
          <h2>Pague com Pix</h2>
          <p className="amount">{brl(total)}</p>
          {reported ? (
            <p className="notice">Recebemos o seu aviso de pagamento. A loja vai conferir e confirmar. Você pode voltar a este link quando quiser.</p>
          ) : !t.pix.code ? (
            <>
              <p className="notice">Seu pedido está reservado. A loja vai enviar o Pix para o seu WhatsApp, {phoneFmt(t.customer.phone)}, em instantes. Depois de pagar, toque no botão abaixo.</p>
              <button className={`btn${busy ? " is-busy" : ""}`} style={{ marginTop: 14 }} onClick={paid}>Já fiz o pagamento</button>
            </>
          ) : (
            <>
              <div className="pixgrid">
                <div className="qr" aria-label="QR Code do Pix" dangerouslySetInnerHTML={{ __html: t.pix.qr_svg }} />
                <div>
                  <ol className="how"><li>Abra o app do seu banco e escolha Pix.</li><li>Leia o QR Code ou use &quot;Pix copia e cola&quot;.</li><li>Confira o valor, pague e volte aqui.</li></ol>
                  <label htmlFor="code">Pix copia e cola</label>
                  <textarea id="code" readOnly rows={4} value={t.pix.code} />
                  <button className="btn line" type="button" style={{ marginTop: 8 }} onClick={copy}>{copied ? "Código copiado" : "Copiar código"}</button>
                </div>
              </div>
              <button className={`btn${busy ? " is-busy" : ""}`} style={{ marginTop: 14 }} onClick={paid}>Já fiz o pagamento</button>
              <p className="hint" style={{ textAlign: "left" }}>A loja confere o pagamento no banco e confirma aqui neste link. As peças ficam reservadas por {t.reserve_hours} horas.</p>
            </>
          )}
        </section>
      )}
      {allBad && (
        <p className="notice bad">
          {t.orders[0].status === "cancelado" ? "Este pedido foi cancelado e não será entregue." : "Este pedido foi devolvido."}
          {s.whatsapp && <> Dúvidas? <a href={`https://wa.me/${s.whatsapp}`} style={{ textDecoration: "underline" }}>Fale com a loja</a>.</>}
        </p>
      )}
      {t.orders.map((o) => <OrderBlock key={o.id} o={o} t={t} token={token} reload={load} />)}
      {t.orders.length > 1 && (
        <section className="orderbox" aria-label="Total da compra">
          <h2>Total da compra</h2>
          <div className="sumbox flat">
            <div><span>Peças</span><b>{brl(t.subtotal_cents)}</b></div>
            <div><span>Entrega</span><b>{brl(t.shipping_cents)}</b></div>
            <div className="tot"><span>Total</span><b>{brl(t.total_cents)}</b></div>
          </div>
        </section>
      )}
      {!allBad && <PromoOptIn token={token} store={s.store_name} initial={t.marketing_opt_in} />}
      {s.whatsapp && (
        <p style={{ marginTop: 14 }}>
          <a className="btn wa" href={`https://wa.me/${s.whatsapp}?text=${encodeURIComponent(`Olá! Sobre o pedido #${nos} da ${s.store_name}`)}`} rel="noopener">Chamar no WhatsApp{s.hours ? ` (${s.hours})` : ""}</a>
        </p>
      )}
      <p className="hint" style={{ textAlign: "left" }}>Tem uma dúvida? Veja as <a href="/perguntas-frequentes" style={{ textDecoration: "underline" }}>perguntas frequentes</a>.</p>
    </div>
  );
}
