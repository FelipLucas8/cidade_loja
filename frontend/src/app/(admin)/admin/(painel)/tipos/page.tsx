"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { useFetch } from "@/lib/hooks";
import { Head, Loading } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";

export default function Tipos() {
  const t = useFetch<{ items: { id: number; name: string; label1: string; label2: string }[] }>("/admin/product-types");
  const act = useAction();
  const [f, setF] = useState({ name: "", label1: "Tamanho", label2: "" });
  async function add(e: React.FormEvent) {
    e.preventDefault();
    if (await act(() => api("/admin/product-types", { json: f }), "Tipo criado.")) { setF({ name: "", label1: "Tamanho", label2: "" }); t.reload(); }
  }
  if (!t.data) return <Loading error={t.error} loading={t.loading} />;
  return (
    <>
      <Head title="Tipos de produto" sub="O tipo define como as opções se chamam: tamanho e cor numa camiseta, número num tênis, voltagem num eletrônico." />
      <div className="card flush"><div className="tablewrap"><table>
        <thead><tr><th>Tipo</th><th>1ª opção</th><th>2ª opção</th></tr></thead>
        <tbody>{t.data.items.map((x) => <tr key={x.id}><td><b>{x.name}</b></td><td>{x.label1}</td><td className="muted">{x.label2 || "—"}</td></tr>)}</tbody>
      </table></div></div>
      <form className="card" onSubmit={add}>
        <h2>Novo tipo</h2>
        <div className="row">
          <div><label>Nome do tipo</label><input required minLength={2} maxLength={60} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} placeholder="Calçado" /></div>
          <div><label>Primeira opção</label><input required maxLength={30} value={f.label1} onChange={(e) => setF({ ...f, label1: e.target.value })} /></div>
          <div><label>Segunda opção (opcional)</label><input maxLength={30} value={f.label2} onChange={(e) => setF({ ...f, label2: e.target.value })} placeholder="Cor" /></div>
        </div>
        <p><button className="btn" type="submit">Criar tipo</button></p>
      </form>
    </>
  );
}
