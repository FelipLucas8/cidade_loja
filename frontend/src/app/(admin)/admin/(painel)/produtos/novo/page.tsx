"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { parseMoney } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { DiscountField, DiscountHint } from "@/components/admin/DiscountField";
import { MaskedInput } from "@/components/MaskedInput";
import { Head, Loading } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";

interface PType { id: number; name: string; label1: string; label2: string }
interface Row { option1: string; option2: string; qty: string }

export default function NovoProduto() {
  const router = useRouter();
  const act = useAction();
  const types = useFetch<{ items: PType[] }>("/admin/product-types");
  const [f, setF] = useState({ name: "", type_id: 0, category: "", brand: "", supplier: "", description: "", price: "", compare: "", cost: "", published_online: true });
  const [rows, setRows] = useState<Row[]>([{ option1: "", option2: "", qty: "" }]);
  const [busy, setBusy] = useState(false);
  const t = types.data?.items.find((x) => x.id === f.type_id);
  useEffect(() => { if (types.data && !f.type_id && types.data.items[0]) setF((o) => ({ ...o, type_id: types.data!.items[0].id })); }, [types.data, f.type_id]);

  const setRow = (i: number, k: keyof Row, v: string) => setRows((r) => r.map((x, j) => (j === i ? { ...x, [k]: v } : x)));
  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    let id = 0;
    const ok = await act(async () => {
      const r = await api<{ id: number }>("/admin/products", { json: {
        name: f.name, type_id: f.type_id, category: f.category, brand: f.brand, supplier: f.supplier, description: f.description,
        price_cents: parseMoney(f.price), ...(parseMoney(f.compare) ? { compare_at_cents: parseMoney(f.compare) } : {}), cost_cents: parseMoney(f.cost), published_online: f.published_online,
        variants: rows.filter((r) => r.option1.trim() || r.option2.trim() || r.qty).map((r) => ({ option1: r.option1, option2: r.option2, qty: Number(r.qty) || 0 })),
      } });
      id = r.id;
    });
    if (ok) router.push(`/admin/produtos/${id}`);
    setBusy(false);
  }
  if (!types.data) return <Loading error={types.error} loading={types.loading} />;
  return (
    <>
      <Head title="Cadastrar produto" sub="Depois de salvar você coloca as fotos." />
      <form className="card" onSubmit={save}>
        <div className="row">
          <div style={{ flex: 2 }}><label htmlFor="name">Nome</label><input id="name" required minLength={2} maxLength={120} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} placeholder="Camiseta Oversized Preta" /></div>
          <div style={{ flex: 1 }}><label htmlFor="type">Tipo de produto</label><select id="type" value={f.type_id} onChange={(e) => setF({ ...f, type_id: Number(e.target.value) })}>{types.data.items.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></div>
        </div>
        <div className="row">
          <div><label htmlFor="cat">Categoria</label><input id="cat" maxLength={80} value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })} placeholder="Camisetas" /></div>
          <div><label htmlFor="brand">Marca</label><input id="brand" maxLength={80} value={f.brand} onChange={(e) => setF({ ...f, brand: e.target.value })} /></div>
          <div><label htmlFor="sup">Fornecedor</label><input id="sup" maxLength={80} value={f.supplier} onChange={(e) => setF({ ...f, supplier: e.target.value })} /></div>
        </div>
        <div className="row">
          <div><label htmlFor="price">Preço de venda (R$)</label><MaskedInput mask="money" id="price" required value={f.price} onValue={(v) => setF({ ...f, price: v })} placeholder="89,90" /></div>
          <DiscountField value={f.compare} onValue={(v) => setF({ ...f, compare: v })} />
          <div><label htmlFor="cost">Custo (R$)</label><MaskedInput mask="money" id="cost" value={f.cost} onValue={(v) => setF({ ...f, cost: v })} placeholder="35,00" /></div>
        </div>
        <DiscountHint price={f.price} value={f.compare} />
        <label htmlFor="desc">Descrição</label><textarea id="desc" maxLength={3000} value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} />
        <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" style={{ width: "auto" }} checked={f.published_online} onChange={(e) => setF({ ...f, published_online: e.target.checked })} />Mostrar na loja online</label>
        <h2 style={{ marginTop: 20 }}>Opções e estoque inicial</h2>
        <p className="muted small">Cada linha é uma peça que você controla ({t?.label1}{t?.label2 ? ` e ${t.label2}` : ""}). O estoque inicial entra no balcão e é dividido com a loja online pela regra de <a href="/admin/estoque" style={{ textDecoration: "underline" }}>Estoque e canais</a>.</p>
        {rows.map((r, i) => (
          <div className="row" key={i} style={{ alignItems: "end" }}>
            <div><label>{t?.label1 || "Tamanho"}</label><input value={r.option1} maxLength={40} onChange={(e) => setRow(i, "option1", e.target.value)} placeholder="M" /></div>
            {t?.label2 ? <div><label>{t.label2}</label><input value={r.option2} maxLength={40} onChange={(e) => setRow(i, "option2", e.target.value)} /></div> : null}
            <div><label>Quantidade</label><MaskedInput mask="int" value={r.qty} onValue={(v) => setRow(i, "qty", v)} placeholder="0" /></div>
            <button type="button" className="btn ghost small" onClick={() => setRows((x) => x.length > 1 ? x.filter((_, j) => j !== i) : x)} aria-label="Remover linha">Remover</button>
          </div>
        ))}
        <p><button type="button" className="btn ghost small" onClick={() => setRows((x) => [...x, { option1: "", option2: "", qty: "" }])}>+ Adicionar opção</button></p>
        <p><button className={`btn${busy ? " is-busy" : ""}`} type="submit">Salvar produto</button> <a className="btn ghost" href="/admin/produtos">Cancelar</a></p>
      </form>
    </>
  );
}
