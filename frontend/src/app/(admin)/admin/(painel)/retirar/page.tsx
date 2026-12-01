"use client";
import { api } from "@/lib/api";
import { dt, phoneFmt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { Head, Loading, Thumb } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";

interface Item { name: string; label: string; option_name: string; qty: number; sku: string; photo: string }
interface PickOrder { id: number; order_no: number; paid_at: string | null; pieces: number; delivery: string; items: Item[] }
interface Store { merchant_id: number; name: string; address: string; whatsapp: string; hours: string; pieces: number; orders: PickOrder[] }
interface Res { stores: Store[]; orders: number; pieces: number }

export default function Retirar() {
  const r = useFetch<Res>("/admin/pickups");
  const act = useAction();
  if (!r.data) return <Loading error={r.error} loading={r.loading} />;
  return (
    <>
      <Head title="Retirar nas lojas" sub={r.data.orders ? `${r.data.pieces} peça(s) de ${r.data.orders} pedido(s) pago(s) esperando retirada.` : "Pedidos pagos de lojas parceiras aparecem aqui para você buscar as peças."} />
      {r.data.stores.length === 0 && <div className="card"><p className="empty">Nada para retirar agora.</p></div>}
      {r.data.stores.map((s) => (
        <div className="card" key={s.merchant_id}>
          <h2>{s.name} <span className="muted small">({s.pieces} peça(s))</span></h2>
          <p className="muted small" style={{ marginTop: 0 }}>{s.address || "Endereço não informado"}{s.hours ? ` · ${s.hours}` : ""}{s.whatsapp ? <> · <a href={`https://wa.me/${s.whatsapp}`} target="_blank" rel="noopener" style={{ textDecoration: "underline" }}>WhatsApp {phoneFmt(s.whatsapp)}</a></> : null}</p>
          {s.orders.map((o) => (
            <div key={o.id} style={{ borderTop: "1px solid var(--line, #ddd)", padding: "10px 0" }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "center" }}>
                <span><a href={`/admin/pedidos/${o.id}`}><b>Pedido #{o.order_no}</b></a> <span className="muted small">pago {dt(o.paid_at)}</span></span>
                <button className="btn small" onClick={async () => { if (await act(() => api(`/admin/orders/${o.id}/picked-up`, { method: "POST" }), "Peças marcadas como retiradas.")) r.reload(); }}>Peças retiradas</button>
              </div>
              <ul className="list">{o.items.map((i, k) => <li key={k}><span className="withthumb"><Thumb src={i.photo} /><span>{i.qty}× <b>{i.name}</b><br /><span className="muted small">{i.option_name}: {i.label} · {i.sku}</span></span></span></li>)}</ul>
            </div>
          ))}
        </div>
      ))}
    </>
  );
}
