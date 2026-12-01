"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { brl, dt, phoneFmt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import type { AdminProfile, Order } from "@/lib/types";
import { firstName } from "@/lib/whatsapp";
import { WhatsAppButton } from "@/components/admin/WhatsAppButton";
import { Head, Loading } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";
import { DeliveryForm } from "@/components/admin/DeliveryForm";

interface Board { today: string; pending_payment: number; columns: { key: string; title: string; hint: string; orders: Order[] }[] }

function hello(o: Order, store: string) {
  const n = firstName(o.customer?.name ?? "");
  const where = o.address?.street ? ` em ${o.address.street}, ${o.address.number}` : "";
  if (o.status === "a_caminho") return `Olá, ${n}! Aqui é da ${store}. Estou a caminho com o seu pedido #${o.order_no}${where}. Tem alguém para receber?`;
  if (o.status === "pronto_retirada") return `Olá, ${n}! Seu pedido #${o.order_no} da ${store} já está pronto para retirada.`;
  if (o.status === "entregue") return `Olá, ${n}! Aqui é da ${store}. Deu tudo certo com o seu pedido #${o.order_no}?`;
  return `Olá, ${n}! Aqui é da ${store}, sobre o seu pedido #${o.order_no}${o.delivery === "entrega" ? " (entrega)" : ""}.`;
}

export default function Entregas() {
  const b = useFetch<Board>("/admin/deliveries");
  const prof = useFetch<AdminProfile>("/admin/profile");
  const store = prof.data?.store_name || "loja";
  const act = useAction();
  const [edit, setEdit] = useState<number | null>(null);
  if (!b.data) return <Loading error={b.error} loading={b.loading} />;
  return (
    <>
      <Head title="Entregas" sub={b.data.pending_payment ? `${b.data.pending_payment} pedido(s) ainda aguardando pagamento.` : "Tudo o que precisa sair da loja."} />
      <div className="board" style={{ display: "grid", gap: 16, gridTemplateColumns: "repeat(auto-fit,minmax(280px,1fr))", alignItems: "start" }}>
        {b.data.columns.map((c) => (
          <section className="bcol" key={c.key}>
            <h2>{c.title} <span className="muted small">({c.orders.length})</span></h2>
            {c.hint && <p className="muted small" style={{ marginTop: -6 }}>{c.hint}</p>}
            {c.orders.length === 0 && <p className="empty">Nada por aqui.</p>}
            {c.orders.map((o) => (
              <article className="bcard card" key={o.id} style={o.late ? { borderColor: "var(--bad)" } : undefined}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}><a href={`/admin/pedidos/${o.id}`}><b>#{o.order_no}</b> {o.customer?.name}</a><b>{brl(o.total_cents)}</b></div>
                {o.customer?.phone && <p className="small" style={{ margin: "4px 0" }}>{phoneFmt(o.customer.phone)}</p>}
                <p className="muted small" style={{ margin: "4px 0" }}>{o.delivery === "entrega" ? `${o.address?.neighborhood ?? ""}` : "Retirada na loja"} · {o.items.reduce((n, i) => n + i.qty, 0)} peça(s)</p>
                {o.is_partner && !o.picked_up_at && ["pago", "separando"].includes(o.status) && <p className="small" style={{ margin: "4px 0" }}><span className="pill warn">Retirar na loja {o.merchant_name}</span></p>}
                <p style={{ margin: "4px 0" }}>{o.eta ? <span className={`pill ${o.late ? "bad" : o.today ? "warn" : ""}`}>{o.late ? "Atrasado: " : ""}{o.eta}</span> : <span className="muted small">Sem dia combinado</span>}{o.courier && <span className="muted small"> · {o.courier}</span>}</p>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  {o.next_label && <button className="btn small" onClick={async () => { if (await act(() => api(`/admin/orders/${o.id}/advance`, { method: "POST" }), "Pedido atualizado.")) b.reload(); }}>{o.next_label}</button>}
                  {o.customer?.phone && <WhatsAppButton phone={o.customer.phone} text={hello(o, store)} label="Chamar no WhatsApp" />}
                  {o.status !== "entregue" && <button className="btn ghost small" onClick={() => setEdit(edit === o.id ? null : o.id)}>Combinar entrega</button>}
                </div>
                {edit === o.id && <div style={{ marginTop: 10 }}><DeliveryForm o={o} onDone={() => { setEdit(null); b.reload(); }} /></div>}
                {o.status === "entregue" && o.done_at.entregue && <p className="muted small" style={{ margin: "6px 0 0" }}>Entregue {dt(o.done_at.entregue)}</p>}
              </article>
            ))}
          </section>
        ))}
      </div>
    </>
  );
}
