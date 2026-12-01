"use client";
import { useEffect, useState } from "react";
import { brl, dt, phoneFmt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { Head, Loading } from "@/components/admin/ui";
import { Pager, usePageSize } from "@/components/admin/Pager";

interface Row { id: number; order_no: number; status: string; status_name: string; delivery: string; customer_name: string; customer_phone: string; total_cents: number; pieces: number; created_at: string; paid_reported: boolean; is_partner?: boolean; merchant_name?: string }
interface Res { items: Row[]; total: number; counts: Record<string, number> }
const SIZES = [25, 50, 100, 200];
const TABS: [string, string, string][] = [["abertos", "Em andamento", "abertos"], ["aguardando_pagamento", "Aguardando pagamento", "aguardando_pagamento"], ["entregue", "Entregues", "entregue"], ["encerrados", "Cancelados e devolvidos", "encerrados"], ["todos", "Todos", "todos"]];

export default function Pedidos() {
  const [tab, setTab] = useState("abertos");
  const [size, setSize] = usePageSize("pedidos", 50, SIZES);
  const [page, setPage] = useState(1);
  useEffect(() => setPage(1), [tab, size]);
  const r = useFetch<Res>(`/admin/orders?status=${tab}&limit=${size}&offset=${(page - 1) * size}`);
  return (
    <>
      <Head title="Pedidos do site" sub="Confirme os pagamentos e acompanhe cada pedido até a entrega." />
      <div className="tabs" role="tablist" style={{ marginBottom: 14 }}>
        {TABS.map(([k, label, c]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)} style={{ all: "unset", cursor: "pointer", padding: "8px 14px", borderBottom: tab === k ? "2px solid var(--accent)" : "2px solid transparent", fontWeight: tab === k ? 600 : 400 }}>
            {label}{r.data && <span className="muted small"> ({r.data.counts[c] ?? 0})</span>}
          </button>
        ))}
      </div>
      {!r.data ? <Loading error={r.error} loading={r.loading} /> : r.data.items.length === 0 ? <div className="card"><p className="empty">Nenhum pedido aqui.</p></div> : (
        <div className="card flush"><div className="tablewrap"><table>
          <thead><tr><th>Pedido</th><th>Cliente</th><th>Entrega</th><th className="n">Total</th><th>Situação</th><th>Feito em</th></tr></thead>
          <tbody>{r.data.items.map((o) => (
            <tr key={o.id}>
              <td><a href={`/admin/pedidos/${o.id}`}><b>#{o.order_no}</b></a></td>
              <td>{o.customer_name}<br /><span className="muted small">{phoneFmt(o.customer_phone)}</span></td>
              <td>{o.delivery === "entrega" ? "Entrega" : "Retirada"} · {o.pieces} peça(s){o.is_partner && <><br /><span className="pill">peças de {o.merchant_name}</span></>}</td>
              <td className="n">{brl(o.total_cents)}</td>
              <td><span className={`pill ${["cancelado", "devolvido"].includes(o.status) ? "bad" : o.status === "aguardando_pagamento" ? "warn" : "ok"}`}>{o.status_name}</span>{o.paid_reported && <span className="pill warn" style={{ marginLeft: 4 }}>cliente avisou que pagou</span>}</td>
              <td className="muted small">{dt(o.created_at)}</td>
            </tr>))}</tbody></table></div>
          <Pager total={r.data.total} page={page} size={size} options={SIZES} onPage={setPage} onSize={setSize} />
        </div>
      )}
    </>
  );
}
