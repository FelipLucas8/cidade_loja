"use client";
import { Fragment, useEffect, useState } from "react";
import { brl, dt, phoneFmt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { Head, Loading } from "@/components/admin/ui";
import { Pager, usePageSize } from "@/components/admin/Pager";

interface Customer { key: string; name: string; phone: string; orders: number; spent_cents: number; avg_cents: number; first: string; last: string; days_since: number; score: number; segment: "quente" | "morno" | "frio"; segment_name: string; loyal: boolean; promo: boolean; place: string; last_order_id: number; last_order_no: number }
interface Res { items: Customer[]; total: number; counts: Record<string, number>; summary: { customers: number; repeat: number; revenue_cents: number; quentes: number; mornos: number; frios: number } }
interface Hist { items: { id: number; order_no: number; status_name: string; total_cents: number; paid_at: string; delivery: string }[] }

const SIZES = [25, 50, 100, 200];
const TABS: [string, string][] = [["", "Todos"], ["quente", "Quentes"], ["morno", "Mornos"], ["frio", "Frios"]];
const SORTS: [string, string][] = [["quentes", "Mais quentes primeiro"], ["gasto", "Quem mais gastou"], ["pedidos", "Quem mais comprou"], ["recente", "Compra mais recente"]];
const PILL = { quente: "pill hot", morno: "pill warn", frio: "pill cold" } as const;

const day = (iso: string) => iso.split("-").reverse().join("/");
const sinceText = (d: number) => (d === 0 ? "hoje" : d === 1 ? "ontem" : `há ${d} dias`);

function History({ k }: { k: string }) {
  const h = useFetch<Hist>(`/admin/customers/${k}/orders`);
  if (!h.data) return <Loading error={h.error} loading={h.loading} />;
  return (
    <ul className="list" style={{ margin: 0 }}>
      {h.data.items.map((o) => (
        <li key={o.id}>
          <span><a href={`/admin/pedidos/${o.id}`}><b>#{o.order_no}</b></a> <span className="muted">· {o.delivery === "entrega" ? "Entrega" : "Retirada"} · {o.status_name}</span></span>
          <span><b>{brl(o.total_cents)}</b> <span className="muted small">{dt(o.paid_at)}</span></span>
        </li>))}
    </ul>
  );
}

export default function Clientes() {
  const [qIn, setQIn] = useState("");
  const [q, setQ] = useState("");
  const [segment, setSegment] = useState("");
  const [sort, setSort] = useState("quentes");
  const [size, setSize] = usePageSize("clientes", 50, SIZES);
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState("");
  useEffect(() => { const t = setTimeout(() => setQ(qIn.trim()), 300); return () => clearTimeout(t); }, [qIn]);
  useEffect(() => { setPage(1); setOpen(""); }, [q, segment, sort, size]);
  const filt = new URLSearchParams({ ...(q ? { q } : {}), ...(segment ? { segment } : {}), sort }).toString();
  const r = useFetch<Res>(`/admin/customers?${filt}&limit=${size}&offset=${(page - 1) * size}`);
  const s = r.data?.summary;

  return (
    <>
      <Head title="Clientes" sub="Quem compra de você pelo site, do mais quente ao mais frio. Os dados vêm dos pedidos pagos, agrupados pelo WhatsApp.">
        <a className="btn ghost" href={`/api/v1/admin/customers/export.csv?${filt}`} download>Baixar CSV</a>
      </Head>

      {s && s.customers > 0 && (
        <div className="grid g4" style={{ marginBottom: 16 }}>
          <div className="card kpi"><span>Clientes</span><b>{s.customers}</b><small>{s.quentes} quente(s) · {s.mornos} morno(s) · {s.frios} frio(s)</small></div>
          <div className="card kpi"><span>Voltaram a comprar</span><b>{s.repeat}</b><small>{Math.round((s.repeat / s.customers) * 100)}% dos clientes</small></div>
          <div className="card kpi"><span>Total comprado</span><b>{brl(s.revenue_cents)}</b><small>nos pedidos pagos do site</small></div>
          <div className="card kpi"><span>Ticket médio por cliente</span><b>{brl(Math.round(s.revenue_cents / s.customers))}</b><small>quanto cada um gastou, em média</small></div>
        </div>
      )}

      <div className="tabs" role="tablist" style={{ marginBottom: 14 }}>
        {TABS.map(([k, label]) => (
          <button key={k || "todos"} role="tab" aria-selected={segment === k} onClick={() => setSegment(k)} style={{ all: "unset", cursor: "pointer", padding: "8px 14px", borderBottom: segment === k ? "2px solid var(--accent)" : "2px solid transparent", fontWeight: segment === k ? 600 : 400 }}>
            {label}{s && <span className="muted small"> ({k ? r.data?.counts[k] ?? 0 : s.customers})</span>}
          </button>))}
      </div>

      <div className="card">
        <div className="row">
          <div style={{ flex: "2 1 220px" }}><label htmlFor="cq">Buscar por nome ou WhatsApp</label><input id="cq" type="search" autoComplete="off" value={qIn} onChange={(e) => setQIn(e.target.value)} placeholder="Ex.: Maria ou 15 99999" /></div>
          <div><label htmlFor="cs">Ordenar por</label><select id="cs" value={sort} onChange={(e) => setSort(e.target.value)}>{SORTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>
        </div>
        <details style={{ marginTop: 10 }}>
          <summary className="small" style={{ cursor: "pointer" }}>Como o cliente fica quente, morno ou frio?</summary>
          <p className="muted small" style={{ margin: "6px 0 0", maxWidth: "70ch" }}>
            Cada cliente ganha de 0 a 100 pontos. Comprou recentemente vale até 40 (cai até zero em 120 dias). Comprou várias vezes vale até 30 (conta até 4 pedidos). Gastou muito vale até 30 (comparado ao cliente que mais gastou).
            Quente: 60 pontos ou mais. Morno: de 30 a 59. Frio: abaixo de 30. Só entram pedidos com pagamento confirmado, sem cancelados e devolvidos. Vendas de balcão não têm dados do cliente, então não aparecem aqui.
          </p>
        </details>
      </div>

      {!r.data ? <Loading error={r.error} loading={r.loading} /> : r.data.total === 0 ? (
        <div className="card"><p className="empty">{s && s.customers > 0 ? "Nenhum cliente com esses filtros." : "Ainda não há clientes. Quando um pedido do site for pago, o cliente aparece aqui."}</p></div>
      ) : (
        <div className="card flush" style={{ marginTop: 16 }}><div className="tablewrap"><table>
          <thead><tr><th>Cliente</th><th>Situação</th><th className="n">Pedidos</th><th className="n">Total gasto</th><th className="n">Ticket médio</th><th>Última compra</th><th></th></tr></thead>
          <tbody>{r.data.items.map((c) => (
            <Fragment key={c.key}>
              <tr>
                <td><b>{c.name}</b>{c.loyal && <span className="pill ok" style={{ marginLeft: 6 }}>fiel</span>}{c.promo && <span className="pill" style={{ marginLeft: 6 }} title="Aceitou receber promoções no WhatsApp">promoções</span>}<br />
                  <a className="muted small" style={{ textDecoration: "underline" }} href={`https://wa.me/${c.phone.replace(/\D/g, "")}`} target="_blank" rel="noopener">{phoneFmt(c.phone)}</a>
                  <span className="muted small"> · {c.place}</span></td>
                <td><span className={PILL[c.segment]}>{c.segment_name}</span><br /><span className="muted small">{c.score} pontos</span></td>
                <td className="n">{c.orders}</td>
                <td className="n"><b>{brl(c.spent_cents)}</b></td>
                <td className="n">{brl(c.avg_cents)}</td>
                <td>{day(c.last)}<br /><span className="muted small">{sinceText(c.days_since)}</span></td>
                <td><button type="button" className="btn ghost small" aria-expanded={open === c.key} onClick={() => setOpen(open === c.key ? "" : c.key)}>{open === c.key ? "Fechar" : "Ver pedidos"}</button></td>
              </tr>
              {open === c.key && <tr><td colSpan={7} style={{ background: "var(--soft, #f6f5f0)" }}><History k={c.key} /></td></tr>}
            </Fragment>))}</tbody></table></div>
          <Pager total={r.data.total} page={page} size={size} options={SIZES} onPage={setPage} onSize={setSize} />
        </div>
      )}
    </>
  );
}
