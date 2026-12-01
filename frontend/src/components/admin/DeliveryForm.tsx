"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { PERIODS, type Order } from "@/lib/types";
import { useAction } from "./Toast";

export function DeliveryForm({ o, onDone }: { o: Order; onDone: () => void }) {
  const act = useAction();
  const [f, setF] = useState({ courier: o.courier, eta_date: o.eta_date, eta_period: o.eta_period, note: o.note });
  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (await act(() => api(`/admin/orders/${o.id}/delivery`, { method: "PUT", json: f }), "Dados da entrega salvos.")) onDone();
  }
  return (
    <form onSubmit={save}>
      <div className="row">
        {o.delivery === "entrega" && <div><label>Quem leva</label><input maxLength={60} value={f.courier} onChange={(e) => setF({ ...f, courier: e.target.value })} placeholder="Nome do entregador" /></div>}
        <div><label>{o.delivery === "entrega" ? "Dia da entrega" : "Dia da retirada"}</label><input type="date" value={f.eta_date} onChange={(e) => setF({ ...f, eta_date: e.target.value })} /></div>
        <div><label>Período</label><select value={f.eta_period} onChange={(e) => setF({ ...f, eta_period: e.target.value })}>{Object.entries(PERIODS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
      </div>
      <label>Recado para o cliente (aparece no link do pedido)</label>
      <input maxLength={240} value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} />
      <p><button className="btn ghost" type="submit">Salvar dados da entrega</button></p>
    </form>
  );
}
