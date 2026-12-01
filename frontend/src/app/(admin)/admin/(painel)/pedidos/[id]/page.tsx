"use client";
import { use, useState } from "react";
import { api } from "@/lib/api";
import { brl, dt, phoneFmt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import type { Order } from "@/lib/types";
import { Head, Loading } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";
import { DeliveryForm } from "@/components/admin/DeliveryForm";

function InvoiceBox({ orderId, onDone }: { orderId: number; onDone: () => void }) {
  const act = useAction();
  const [v, setV] = useState("");
  const digits = v.replace(/\D/g, "");
  return (
    <form onSubmit={async (e) => { e.preventDefault(); if (await act(() => api(`/admin/orders/${orderId}/invoice`, { method: "PUT", json: digits.length > 9 ? { key: digits } : { number: digits } }), "Nota fiscal salva.")) { setV(""); onDone(); } }} style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
      <label className="sr" htmlFor="nfb">Chave de acesso ou número da nota</label>
      <input id="nfb" style={{ flex: 1, minWidth: 240 }} inputMode="numeric" placeholder="Chave (44 números) ou número da nota" value={v} onChange={(e) => setV(e.target.value)} />
      <button className="btn ghost" type="submit" disabled={!digits}>Salvar nota</button>
    </form>
  );
}

export default function PedidoAdmin({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const r = useFetch<Order>(`/admin/orders/${id}`);
  const act = useAction();
  const [note, setNote] = useState("");
  if (!r.data) return <Loading error={r.error} loading={r.loading} />;
  const o = r.data;
  const a = o.address!;
  const run = async (path: string, ok: string, json?: unknown) => { if (await act(() => api(`/admin/orders/${o.id}/${path}`, { method: "POST", json }), ok)) r.reload(); };
  const open = !["cancelado", "devolvido", "entregue"].includes(o.status);
  return (
    <>
      <Head title={`Pedido #${o.order_no}`} sub={`${o.status_name} · feito em ${dt(o.created_at)}`}>
        <a className="btn ghost" href="/admin/pedidos">Voltar</a>
        {o.status === "aguardando_pagamento" && <button className="btn" onClick={() => { if (confirm(`Confirmar que o Pix de ${brl(o.total_cents)} caiu na sua conta?`)) run("confirm-payment", "Pagamento confirmado."); }}>Confirmar pagamento</button>}
        {o.next_label && o.status !== "aguardando_pagamento" && <button className="btn" onClick={() => run("advance", "Pedido atualizado.")}>{o.next_label}</button>}
      </Head>
      {o.is_partner && <div className="banner" style={{ borderColor: o.picked_up_at || o.status === "aguardando_pagamento" ? undefined : "#c9b27a" }}><div><b>Peças da loja parceira {o.merchant_name}.</b> <span className="muted">{o.status === "aguardando_pagamento" ? "Depois de confirmar o pagamento, retire as peças na loja." : o.picked_up_at ? `Peças retiradas em ${dt(o.picked_up_at)}.` : "As peças ainda estão na loja parceira. Retire e marque como retiradas antes de sair para entrega."}</span></div>
        {!o.picked_up_at && ["pago", "separando"].includes(o.status) && <button className="btn small" onClick={() => run("picked-up", "Peças marcadas como retiradas.")}>Peças retiradas</button>}</div>}
      {o.paid_reported && o.status === "aguardando_pagamento" && <div className="banner"><div><b>O cliente avisou que pagou.</b> <span className="muted">Confira no app do banco e confirme.</span></div></div>}
      <div className="grid g2">
        <div className="card">
          <h2>Cliente</h2>
          <p style={{ margin: 0 }}><b>{o.customer?.name}</b><br />
            <a href={`https://wa.me/55${(o.customer?.phone ?? "").replace(/\D/g, "").replace(/^55(?=\d{11}$)/, "")}`} target="_blank" rel="noopener" style={{ textDecoration: "underline" }}>{phoneFmt(o.customer?.phone)}</a></p>
          <h3 style={{ marginTop: 14 }}>{o.delivery === "entrega" ? "Entregar em" : "Retirada na loja"}</h3>
          {o.delivery === "entrega" ? <p style={{ margin: 0 }}>{a.street}, {a.number}{a.complement ? ` (${a.complement})` : ""}<br />{a.neighborhood} · {a.city}{a.uf ? `/${a.uf}` : ""}<br />CEP {a.cep}{a.checked ? "" : " (não conferido)"}</p> : <p className="muted" style={{ margin: 0 }}>O cliente vai buscar.</p>}
        </div>
        <div className="card">
          <h2>Valores</h2>
          <div className="list"><li style={{ listStyle: "none" }}><span>Peças</span><b>{brl(o.subtotal_cents)}</b></li><li style={{ listStyle: "none" }}><span>Entrega</span><b>{brl(o.shipping_cents)}</b></li><li style={{ listStyle: "none" }}><span><b>Total</b></span><b>{brl(o.total_cents)}</b></li></div>
          {o.profit_cents != null && <p className="muted small" style={{ marginBottom: 0 }}>Lucro estimado nas peças: {brl(o.profit_cents)}{o.commission_bps ? ` · Comissão da plataforma: ${brl(o.platform_fee_cents)}` : ""}</p>}
        </div>
        {o.is_partner && o.paid_at && !["cancelado", "devolvido"].includes(o.status) && (
          <div className="card" style={{ gridColumn: "1/-1" }}><h2>Nota fiscal</h2>
            {o.invoice ? <p style={{ margin: 0 }}>Nota nº <b>{o.invoice.number}</b>{o.invoice.key && <><br /><span className="muted small" style={{ overflowWrap: "anywhere" }}>Chave: {o.invoice.key}</span></>}</p>
              : <p className="muted small" style={{ marginTop: 0 }}>A loja {o.merchant_name} emite a nota com o CNPJ dela. Quando ela mandar, informe a chave de acesso (44 números) ou só o número.</p>}
            <InvoiceBox orderId={o.id} onDone={r.reload} />
          </div>
        )}
        <div className="card flush" style={{ gridColumn: "1/-1" }}><h2>Itens</h2><div className="tablewrap"><table>
          <thead><tr><th>Peça</th><th>Opção</th><th className="n">Qtd</th><th className="n">Preço</th><th className="n">Total</th></tr></thead>
          <tbody>{o.items.map((i) => <tr key={i.id}><td><b>{i.name}</b><br /><span className="muted small">{i.sku}</span></td><td>{i.label}</td><td className="n">{i.qty}</td><td className="n">{brl(i.unit_price_cents)}</td><td className="n">{brl(i.unit_price_cents * i.qty)}</td></tr>)}</tbody></table></div></div>
        {open && o.status !== "aguardando_pagamento" && <div className="card" style={{ gridColumn: "1/-1" }}><h2>Entrega</h2><DeliveryForm o={o} onDone={r.reload} /></div>}
        {o.return_requested && <div className="card" style={{ gridColumn: "1/-1" }}><h2>Pedido de devolução</h2><p>O cliente pediu para devolver{o.return_reason ? `: “${o.return_reason}”` : "."} Situação: <b>{o.return_status || "pendente"}</b>.</p>
          {o.return_status === "requested" || !o.return_status ? <p><button className="btn ghost" onClick={() => { if (confirm("Marcar como devolvido? As peças voltam ao estoque.")) run("cancel", "Devolução registrada.", { note: "Devolução aceita" }); }}>Aceitar devolução</button>{" "}
            <button className="btn ghost danger" onClick={() => { const n = prompt("Motivo para recusar (o cliente vai ver):"); if (n) run("reject-return", "Devolução recusada.", { note: n }); }}>Recusar</button></p> : null}</div>}
        <div className="card" style={{ gridColumn: "1/-1" }}><h2>Histórico</h2>
          <ul className="list">{[...o.events].reverse().map((e, i) => <li key={i}><span><b>{e.status_name}</b>{e.note ? <span className="muted"> · {e.note}</span> : null}</span><span className="muted small">{dt(e.at)} · {e.actor}</span></li>)}</ul></div>
        {open && <div className="card" style={{ gridColumn: "1/-1" }}><h2>Cancelar pedido</h2>
          <p className="muted small">As peças reservadas voltam para o estoque{["pago", "separando", "a_caminho", "pronto_retirada"].includes(o.status) ? ". Como o pagamento já foi confirmado, devolva o Pix ao cliente por fora do sistema" : ""}.</p>
          <div className="row" style={{ alignItems: "end" }}><div style={{ flex: 3 }}><label>Motivo (o cliente vê)</label><input maxLength={240} value={note} onChange={(e) => setNote(e.target.value)} /></div>
            <button className="btn ghost danger" onClick={() => { if (confirm("Cancelar este pedido?")) run("cancel", "Pedido cancelado.", { note }); }}>Cancelar pedido</button></div></div>}
      </div>
    </>
  );
}
