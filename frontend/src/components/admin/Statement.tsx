"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { brl, dt } from "@/lib/format";
import { useAction } from "./Toast";

export interface StLine {
  order_id: number; order_no: number; paid_at: string; status: string; status_name: string; state: "andamento" | "liberado" | "repassado" | "cancelado"; state_name: string;
  items: { name: string; label: string; option_name: string; qty: number; unit_price_cents: number; sku: string }[]; pieces: number;
  gross_cents: number; commission_bps: number; fee_cents: number; net_cents: number;
  invoice: { number: string; key: string } | null; invoice_pending: boolean; delivery: string; picked_up: boolean;
  buyer?: { name: string; address: string; neighborhood: string; city: string; uf: string; cep: string };
}
export interface Statement {
  store: string; plan: string; plan_name: string; monthly_fee_cents: number; billing_status: string; billing_name: string; regret_days: number; pix_key: string; share_buyer_for_invoice: boolean;
  totals: { gross_cents: number; fee_cents: number; net_cents: number; released_cents: number; paid_out_cents: number; in_progress_cents: number };
  lines: StLine[]; payouts: { id: number; amount_cents: number; reference: string; paid_at: string | null }[];
}

const PILL: Record<string, string> = { andamento: "warn", liberado: "ok", repassado: "", cancelado: "bad" };

function InvoiceForm({ line, onDone }: { line: StLine; onDone: () => void }) {
  const act = useAction();
  const [v, setV] = useState("");
  const digits = v.replace(/\D/g, "");
  const isKey = digits.length > 9;
  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (await act(() => api(`/admin/orders/${line.order_id}/invoice`, { method: "PUT", json: isKey ? { key: digits } : { number: digits } }), "Nota fiscal salva.")) { setV(""); onDone(); }
  }
  return (
    <form onSubmit={save} style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
      <label className="sr" htmlFor={`nf${line.order_id}`}>Chave de acesso ou número da nota</label>
      <input id={`nf${line.order_id}`} style={{ width: 230 }} inputMode="numeric" placeholder="Chave (44 números) ou número" value={v} onChange={(e) => setV(e.target.value)} />
      <button className="btn small ghost" type="submit" disabled={!digits}>Salvar nota</button>
    </form>
  );
}

/** Extrato de uma loja parceira. `onPayout` só é passado na visão da Cidade Loja. */
export function StatementView({ s, reload, onPayout }: { s: Statement; reload: () => void; onPayout?: (reference: string) => Promise<void> }) {
  const [ref, setRef] = useState("");
  const [busy, setBusy] = useState(false);
  const t = s.totals;
  const pendingInvoices = s.lines.filter((l) => l.invoice_pending).length;
  return (
    <>
      <div className="grid g4" style={{ marginBottom: 16 }}>
        <div className="card kpi"><span>Vendido pelo site</span><b>{brl(t.gross_cents)}</b><small>antes da comissão</small></div>
        <div className="card kpi"><span>Comissão da Cidade Loja</span><b>{brl(t.fee_cents)}</b><small>já descontada abaixo</small></div>
        <div className="card kpi"><span>Liberado para repasse</span><b>{brl(t.released_cents)}</b><small>entregue há mais de {s.regret_days} dias</small></div>
        <div className="card kpi"><span>Em andamento</span><b>{brl(t.in_progress_cents)}</b><small>já repassado: {brl(t.paid_out_cents)}</small></div>
      </div>
      <div className="card">
        <p style={{ margin: 0 }}><b>{s.plan_name}</b>{s.monthly_fee_cents > 0 ? ` · mensalidade ${brl(s.monthly_fee_cents)}` : ""} · cobrança: <span className={`pill ${s.billing_status === "overdue" ? "bad" : s.billing_status === "trial" ? "warn" : "ok"}`}>{s.billing_name}</span></p>
        <p className="muted small" style={{ marginBottom: 0 }}>O valor da venda só é repassado depois que o cliente recebe e o prazo de desistência de {s.regret_days} dias passa. A nota fiscal ao cliente é emitida pela loja que vendeu a peça, com o CNPJ dela.</p>
      </div>
      {onPayout && (
        <div className="card">
          <h2>Repasse</h2>
          <p className="muted small" style={{ marginTop: 0 }}>Faça o Pix para a loja por fora do sistema{s.pix_key ? ` (chave Pix cadastrada: ${s.pix_key})` : " (a loja ainda não informou a chave Pix)"}, depois registre aqui.</p>
          <div className="row" style={{ alignItems: "end" }}>
            <div style={{ flex: 3 }}><label htmlFor="pref">Comprovante ou observação (opcional)</label><input id="pref" maxLength={80} value={ref} onChange={(e) => setRef(e.target.value)} /></div>
            <button className={`btn${busy ? " is-busy" : ""}`} disabled={t.released_cents <= 0 || busy} onClick={async () => { if (!confirm(`Registrar o repasse de ${brl(t.released_cents)}?`)) return; setBusy(true); await onPayout(ref); setRef(""); setBusy(false); }}>
              Registrar repasse de {brl(t.released_cents)}
            </button>
          </div>
        </div>
      )}
      {pendingInvoices > 0 && <div className="banner" style={{ borderColor: "#c9b27a" }}><div><b>{pendingInvoices} pedido(s) sem nota fiscal.</b> <span className="muted">Emita a nota no seu sistema com o CNPJ da loja e informe a chave de acesso abaixo.</span></div></div>}
      {s.lines.length === 0 ? <div className="card"><p className="empty">Ainda não há vendas pelo site.</p></div> : (
        <div className="card flush"><div className="tablewrap"><table>
          <thead><tr><th>Pedido</th><th>Peças</th><th className="n">Venda</th><th className="n">Comissão</th><th className="n">Você recebe</th><th>Situação</th><th>Nota fiscal</th></tr></thead>
          <tbody>{s.lines.map((l) => (
            <tr key={l.order_id}>
              <td><b>#{l.order_no}</b><br /><span className="muted small">{dt(l.paid_at)}</span></td>
              <td>{l.items.map((i, k) => <div key={k}>{i.qty}× {i.name} <span className="muted small">({i.option_name}: {i.label})</span></div>)}
                {l.buyer && <div className="muted small" style={{ marginTop: 4 }}>Comprador: {l.buyer.name}. {l.delivery === "entrega" ? `${l.buyer.address}, ${l.buyer.neighborhood}, ${l.buyer.city}${l.buyer.uf ? `/${l.buyer.uf}` : ""}, CEP ${l.buyer.cep}` : "Retirada"}</div>}
              </td>
              <td className="n">{brl(l.gross_cents)}</td>
              <td className="n">{l.commission_bps ? `${brl(l.fee_cents)} (${l.commission_bps / 100}%)` : "—"}</td>
              <td className="n"><b>{brl(l.net_cents)}</b></td>
              <td><span className={`pill ${PILL[l.state]}`}>{l.state_name}</span>{l.state !== "cancelado" && l.status !== l.state && <div className="muted small">{l.status_name}</div>}</td>
              <td>{l.invoice ? <span>Nº {l.invoice.number}{l.invoice.key && <><br /><span className="muted small" style={{ overflowWrap: "anywhere" }}>{l.invoice.key}</span></>}</span> : l.state === "cancelado" ? <span className="muted small">—</span> : <InvoiceForm line={l} onDone={reload} />}</td>
            </tr>))}</tbody></table></div></div>
      )}
      {s.payouts.length > 0 && (
        <div className="card"><h2>Repasses feitos</h2>
          <ul className="list">{s.payouts.map((p) => <li key={p.id}><span>{p.paid_at ? dt(p.paid_at) : ""}{p.reference ? <span className="muted"> · {p.reference}</span> : null}</span><b>{brl(p.amount_cents)}</b></li>)}</ul></div>
      )}
    </>
  );
}
