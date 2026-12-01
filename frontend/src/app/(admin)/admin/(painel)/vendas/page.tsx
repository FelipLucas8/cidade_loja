"use client";
import { useMemo, useState } from "react";
import { api } from "@/lib/api";
import { brl, dt, moneyField, parseMoney } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { MaskedInput } from "@/components/MaskedInput";
import { Head, Loading, Thumb } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";

interface Sellable { variant_id: number; product_id: number; name: string; code: string; label: string; option_name: string; photo: string; available: number; price_cents: number }
interface Sale { id: number; at: string; qty: number; reason: string; channel: string; product: string; label: string; price: number; revenue: number; profit: number; ref_type: string; order_id: number | null; refunded: boolean; can_refund: boolean }
interface Line { variant_id: number; qty: number; price: string }
const CH: Record<string, string> = { store: "Balcão", online: "Loja online" };

export default function Vendas() {
  const [days, setDays] = useState(30);
  const sellable = useFetch<{ items: Sellable[] }>("/admin/stock/sellable");
  const sales = useFetch<{ items: Sale[]; revenue_cents: number; profit_cents: number }>(`/admin/sales?days=${days}`);
  const act = useAction();
  const [q, setQ] = useState("");
  const [lines, setLines] = useState<Line[]>([]);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const by = useMemo(() => new Map((sellable.data?.items ?? []).map((s) => [s.variant_id, s])), [sellable.data]);
  const found = useMemo(() => {
    const n = q.trim().toLowerCase();
    return (sellable.data?.items ?? []).filter((s) => s.available > 0 && !lines.some((l) => l.variant_id === s.variant_id) && (!n || `${s.name} ${s.code} ${s.label}`.toLowerCase().includes(n))).slice(0, 8);
  }, [sellable.data, q, lines]);
  const total = lines.reduce((n, l) => n + (parseMoney(l.price) || 0) * l.qty, 0);

  function add(s: Sellable) { setLines((x) => [...x, { variant_id: s.variant_id, qty: 1, price: moneyField(s.price_cents) }]); setQ(""); }
  async function submit() {
    setBusy(true);
    const ok = await act(() => api("/admin/sales/counter", { json: { lines: lines.map((l) => ({ variant_id: l.variant_id, qty: l.qty, unit_price_cents: parseMoney(l.price) })), note } }), "Venda registrada.");
    setBusy(false);
    if (ok) { setLines([]); setNote(""); sellable.reload(); sales.reload(); }
  }
  return (
    <>
      <Head title="Vendas" sub="Registre as vendas do balcão e veja o histórico de todos os canais.">
        <a className="btn ghost" href={`/api/v1/admin/export/sales.csv?days=${days}`}>Baixar vendas (Excel)</a>
      </Head>
      <div className="card">
        <h2>Registrar venda no balcão</h2>
        <label htmlFor="busca">Buscar peça (nome, código ou tamanho)</label>
        <input id="busca" type="search" autoComplete="off" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Digite para buscar" />
        {q && (
          <ul className="list" style={{ border: "1px solid var(--line)", borderRadius: 8, marginTop: 6 }}>
            {found.length ? found.map((s) => (
              <li key={s.variant_id}><button type="button" className="lnk" style={{ all: "unset", cursor: "pointer", display: "flex", gap: 10, alignItems: "center", width: "100%" }} onClick={() => add(s)}>
                <Thumb src={s.photo} /><span><b>{s.name}</b> · {s.label}<br /><span className="muted small">{s.available} disponível(is) · {brl(s.price_cents)}</span></span></button></li>
            )) : <li className="muted">Nenhuma peça disponível com esse nome.</li>}
          </ul>
        )}
        {lines.length > 0 && (
          <div className="tablewrap" style={{ marginTop: 12 }}><table>
            <thead><tr><th>Peça</th><th>Quantidade</th><th>Preço de cada (R$)</th><th /></tr></thead>
            <tbody>
              {lines.map((l, i) => {
                const s = by.get(l.variant_id)!;
                return (
                  <tr key={l.variant_id}>
                    <td><b>{s.name}</b><br /><span className="muted small">{s.label}</span></td>
                    <td><select value={l.qty} onChange={(e) => setLines((x) => x.map((y, j) => j === i ? { ...y, qty: Number(e.target.value) } : y))} style={{ width: 80 }}>{Array.from({ length: Math.min(s.available, 20) }, (_, k) => k + 1).map((n) => <option key={n}>{n}</option>)}</select></td>
                    <td><MaskedInput mask="money" value={l.price} onValue={(v) => setLines((x) => x.map((y, j) => j === i ? { ...y, price: v } : y))} style={{ width: 120 }} /></td>
                    <td><button className="btn ghost small" onClick={() => setLines((x) => x.filter((_, j) => j !== i))}>Tirar</button></td>
                  </tr>
                );
              })}
            </tbody></table></div>
        )}
        {lines.length > 0 && (
          <>
            <label htmlFor="obs">Observação (opcional)</label><input id="obs" maxLength={200} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Ex.: cliente pagou no Pix" />
            <p style={{ fontSize: "1.1rem" }}>Total: <b>{brl(total)}</b></p>
            <button className={`btn${busy ? " is-busy" : ""}`} onClick={submit}>Registrar venda</button>
          </>
        )}
      </div>
      <div className="card flush">
        <div style={{ padding: "16px 18px 0", display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
          <h2 style={{ margin: 0, flex: 1 }}>Histórico</h2>
          <select aria-label="Período" value={days} onChange={(e) => setDays(Number(e.target.value))} style={{ width: "auto" }}><option value={7}>7 dias</option><option value={30}>30 dias</option><option value={90}>90 dias</option></select>
        </div>
        {!sales.data ? <Loading error={sales.error} loading={sales.loading} /> : (
          <>
            <p className="muted small" style={{ padding: "0 18px" }}>Total: <b>{brl(sales.data.revenue_cents)}</b> · Lucro estimado: <b>{brl(sales.data.profit_cents)}</b></p>
            {sales.data.items.length ? <div className="tablewrap"><table>
              <thead><tr><th>Quando</th><th>Peça</th><th>Canal</th><th className="n">Qtd</th><th className="n">Total</th><th /></tr></thead>
              <tbody>{sales.data.items.map((s) => (
                <tr key={s.id} style={s.qty < 0 || s.refunded ? { opacity: 0.6 } : undefined}>
                  <td className="muted small">{dt(s.at)}</td>
                  <td><b>{s.product}</b> <span className="muted small">{s.label}</span>{s.order_id && <> <a href={`/admin/pedidos/${s.order_id}`} className="small" style={{ textDecoration: "underline" }}>pedido</a></>}</td>
                  <td>{CH[s.channel] ?? s.channel}</td>
                  <td className="n">{s.qty}</td><td className="n">{brl(s.revenue)}</td>
                  <td>{s.refunded ? <span className="pill">devolvida</span> : s.can_refund ? <button className="btn ghost small" onClick={async () => { if (confirm("Devolver esta venda? A peça volta para o estoque.") && (await act(() => api(`/admin/sales/counter/${s.id}/refund`, { method: "POST" }), "Venda devolvida."))) { sales.reload(); sellable.reload(); } }}>Devolver</button> : null}</td>
                </tr>))}</tbody></table></div> : <p className="empty" style={{ padding: "6px 18px 16px" }}>Nenhuma venda neste período.</p>}
          </>
        )}
      </div>
    </>
  );
}
