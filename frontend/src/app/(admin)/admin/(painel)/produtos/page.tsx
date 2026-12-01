"use client";
import { useEffect, useState } from "react";
import { brl } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { Head, Loading, Thumb } from "@/components/admin/ui";
import { Pager, usePageSize } from "@/components/admin/Pager";

export interface AdminProduct {
  id: number; code: string; name: string; category: string; brand: string; price_cents: number; compare_at_cents?: number | null; cost_cents: number; active: boolean; published_online: boolean;
  type: { id: number; name: string; label1: string; label2: string } | null; photo: string;
  stock: { total: number; store: number; online: number; reserved: number }; low: boolean; variants_count: number;
}

const SIZES = [25, 50, 100, 200];

export default function Produtos() {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("active");
  const [low, setLow] = useState(false);
  const [size, setSize] = usePageSize("produtos", 50, SIZES);
  const [page, setPage] = useState(1);
  useEffect(() => setPage(1), [q, status, low, size]);
  const qs = new URLSearchParams({ q, status, ...(low ? { low: "true" } : {}), limit: String(size), offset: String((page - 1) * size) }).toString();
  const list = useFetch<{ total: number; items: AdminProduct[] }>(`/admin/products?${qs}`);
  return (
    <>
      <Head title="Produtos" sub={list.data ? `${list.data.total} produto(s)` : ""}>
        <a className="btn ghost" href="/api/v1/admin/export/stock.csv">Baixar estoque (Excel)</a>
        <a className="btn" href="/admin/produtos/novo">Cadastrar produto</a>
      </Head>
      <div className="card">
        <div className="row" style={{ alignItems: "end" }}>
          <div style={{ flex: 3 }}><label htmlFor="q">Buscar por nome, código, categoria ou marca</label><input id="q" type="search" value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <div style={{ flex: 1 }}><label htmlFor="st">Situação</label><select id="st" value={status} onChange={(e) => setStatus(e.target.value)}><option value="active">Ativos</option><option value="inactive">Inativos</option><option value="">Todos</option></select></div>
          <div style={{ flex: 1 }}><label style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 28 }}><input type="checkbox" style={{ width: "auto" }} checked={low} onChange={(e) => setLow(e.target.checked)} />Só estoque baixo</label></div>
        </div>
      </div>
      {!list.data ? <Loading error={list.error} loading={list.loading} /> : list.data.items.length === 0 ? (
        <div className="card"><p className="empty">Nenhum produto encontrado. <a href="/admin/produtos/novo" style={{ textDecoration: "underline" }}>Cadastrar o primeiro</a></p></div>
      ) : (
        <div className="card flush"><div className="tablewrap"><table>
          <thead><tr><th>Produto</th><th>Preço</th><th className="n">Balcão</th><th className="n">Online</th><th className="n">Total</th><th>Situação</th></tr></thead>
          <tbody>
            {list.data.items.map((p) => (
              <tr key={p.id}>
                <td><span className="withthumb"><Thumb src={p.photo} /><span><a href={`/admin/produtos/${p.id}`}><b>{p.name}</b></a><br /><span className="muted small">{p.code}{p.category ? ` · ${p.category}` : ""}</span></span></span></td>
                <td>{p.compare_at_cents ? <><s className="muted small">{brl(p.compare_at_cents)}</s><br /></> : null}{brl(p.price_cents)}</td>
                <td className="n">{p.stock.store}</td>
                <td className="n">{p.stock.online}{p.stock.reserved ? <span className="muted small"> ({p.stock.reserved} reserv.)</span> : null}</td>
                <td className="n"><b>{p.stock.total}</b></td>
                <td>{!p.active ? <span className="pill">inativo</span> : p.stock.total === 0 ? <span className="pill bad">esgotado</span> : p.low ? <span className="pill warn">estoque baixo</span> : <span className="pill ok">ok</span>}{p.active && !p.published_online && <span className="pill" style={{ marginLeft: 4 }}>fora do site</span>}</td>
              </tr>
            ))}
          </tbody></table></div>
          <Pager total={list.data.total} page={page} size={size} options={SIZES} onPage={setPage} onSize={setSize} />
        </div>
      )}
    </>
  );
}
