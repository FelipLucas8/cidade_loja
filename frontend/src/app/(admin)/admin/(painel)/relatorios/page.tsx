"use client";
import { useEffect, useMemo, useState } from "react";
import { brl } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { Head, Loading } from "@/components/admin/ui";
import { Pager, usePageSize } from "@/components/admin/Pager";

interface Options { categories: string[]; types: { id: number; name: string }[]; users: { id: number; name: string }[]; channels: { code: string; name: string }[]; actions: { code: string; group: string; name: string }[]; today: string }
interface Row { id: string; kind: "stock" | "catalog"; at_label: string; action: string; action_label: string; product_id: number; code: string; product: string; option: string; sku: string; channel_label: string; qty: number | null; value_cents: number | null; user: string; detail: string }
interface Result { items: Row[]; total: number; summary: { per_action: { action: string; label: string; count: number }[]; pieces_in: number; pieces_out: number; sold_units: number; sold_cents: number } }

const SIZES = [25, 50, 100, 200];
const ymd = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const addDays = (iso: string, n: number) => { const d = new Date(iso + "T12:00:00"); d.setDate(d.getDate() + n); return ymd(d); };
const PERIODS = [["today", "Hoje"], ["7", "Últimos 7 dias"], ["30", "Últimos 30 dias"], ["month", "Este mês"], ["lastmonth", "Mês passado"], ["all", "Tudo"], ["custom", "Escolher datas"]] as const;

function range(period: string, today: string, from: string, to: string): [string, string] {
  if (period === "today") return [today, today];
  if (period === "7") return [addDays(today, -6), today];
  if (period === "30") return [addDays(today, -29), today];
  if (period === "month") return [today.slice(0, 8) + "01", today];
  if (period === "lastmonth") { const first = today.slice(0, 8) + "01"; const end = addDays(first, -1); return [end.slice(0, 8) + "01", end]; }
  if (period === "all") return ["", ""];
  return [from, to];
}

export default function Relatorios() {
  const opts = useFetch<Options>("/admin/reports/options");
  const [period, setPeriod] = useState("30");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [q, setQ] = useState("");
  const [dq, setDq] = useState("");
  const [category, setCategory] = useState("");
  const [typeId, setTypeId] = useState("");
  const [channel, setChannel] = useState("");
  const [userId, setUserId] = useState("");
  const [actions, setActions] = useState<string[]>([]);
  const [productId, setProductId] = useState("");
  const [size, setSize] = usePageSize("relatorios", 50, SIZES);
  const [page, setPage] = useState(1);

  useEffect(() => { const p = new URLSearchParams(window.location.search).get("product_id"); if (p && /^\d+$/.test(p)) { setProductId(p); setPeriod("all"); } }, []);
  useEffect(() => { const t = setTimeout(() => setDq(q), 350); return () => clearTimeout(t); }, [q]);

  const today = opts.data?.today ?? ymd(new Date());
  const [df, dt] = range(period, today, from, to);
  const filterQs = useMemo(() => {
    const p = new URLSearchParams();
    if (df) p.set("date_from", df);
    if (dt) p.set("date_to", dt);
    if (dq.trim()) p.set("q", dq.trim());
    if (productId) p.set("product_id", productId);
    if (category) p.set("category", category);
    if (typeId) p.set("type_id", typeId);
    if (channel) p.set("channel", channel);
    if (userId) p.set("user_id", userId);
    actions.forEach((a) => p.append("action", a));
    return p.toString();
  }, [df, dt, dq, productId, category, typeId, channel, userId, actions]);
  useEffect(() => setPage(1), [filterQs, size]);

  const data = useFetch<Result>(opts.data ? `/admin/reports/activity?${filterQs}&limit=${size}&offset=${(page - 1) * size}` : null);
  const prod = useFetch<{ name: string; code: string }>(productId ? `/admin/products/${productId}` : null);
  const res = data.data;
  const toggle = (code: string) => setActions((a) => (a.includes(code) ? a.filter((x) => x !== code) : [...a, code]));
  const dirty = period !== "30" || q || category || typeId || channel || userId || actions.length || productId;
  const clear = () => { setPeriod("30"); setQ(""); setCategory(""); setTypeId(""); setChannel(""); setUserId(""); setActions([]); setProductId(""); if (window.location.search) window.history.replaceState(null, "", "/admin/relatorios"); };
  const groups = useMemo(() => { const g = new Map<string, Options["actions"]>(); (opts.data?.actions ?? []).forEach((a) => g.set(a.group, [...(g.get(a.group) ?? []), a])); return [...g]; }, [opts.data]);
  const dl = (fmt: string) => `/api/v1/admin/reports/activity/export?${filterQs}${filterQs ? "&" : ""}format=${fmt}`;

  return (
    <>
      <Head title="Relatórios" sub="Tudo o que aconteceu com os produtos: entradas, vendas, ajustes, devoluções e alterações no cadastro. Filtre e baixe em Excel.">
        <a className="btn" href={dl("xlsx")} download>Baixar Excel</a>
        <a className="btn ghost" href={dl("csv")} download>Baixar CSV</a>
      </Head>

      <div className="card">
        <div className="row">
          <div><label htmlFor="per">Período</label><select id="per" value={period} onChange={(e) => setPeriod(e.target.value)}>{PERIODS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>
          {period === "custom" && <>
            <div><label htmlFor="de">De</label><input id="de" type="date" max={today} value={from} onChange={(e) => setFrom(e.target.value)} /></div>
            <div><label htmlFor="ate">Até</label><input id="ate" type="date" max={today} value={to} onChange={(e) => setTo(e.target.value)} /></div>
          </>}
          <div style={{ flex: "2 1 200px" }}><label htmlFor="rq">Buscar produto (nome, código ou SKU)</label><input id="rq" type="search" autoComplete="off" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ex.: camiseta" /></div>
        </div>
        <div className="row" style={{ marginTop: 10 }}>
          <div><label htmlFor="cat">Categoria</label><select id="cat" value={category} onChange={(e) => setCategory(e.target.value)}><option value="">Todas</option>{opts.data?.categories.map((c) => <option key={c}>{c}</option>)}</select></div>
          <div><label htmlFor="tp">Tipo de produto</label><select id="tp" value={typeId} onChange={(e) => setTypeId(e.target.value)}><option value="">Todos</option>{opts.data?.types.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</select></div>
          <div><label htmlFor="ch">Canal</label><select id="ch" value={channel} onChange={(e) => setChannel(e.target.value)}><option value="">Todos</option>{opts.data?.channels.map((c) => <option key={c.code} value={c.code}>{c.name}</option>)}</select></div>
          <div><label htmlFor="us">Responsável</label><select id="us" value={userId} onChange={(e) => setUserId(e.target.value)}><option value="">Todos</option>{opts.data?.users.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}</select></div>
        </div>
        {channel && <p className="muted small" style={{ margin: "8px 0 0" }}>Alterações no cadastro não pertencem a um canal e ficam de fora quando você escolhe um.</p>}
        <fieldset style={{ border: 0, padding: 0, margin: "14px 0 0" }}>
          <legend className="small" style={{ fontWeight: 600, marginBottom: 6 }}>Tipo de ação {actions.length === 0 && <span className="muted" style={{ fontWeight: 400 }}>(todas)</span>}</legend>
          {groups.map(([g, list]) => (
            <div key={g} style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", margin: "0 0 6px" }}>
              <span className="muted small" style={{ minWidth: 60 }}>{g}</span>
              {list.map((a) => (
                <label key={a.code} className={`pill${actions.includes(a.code) ? " ok" : ""}`} style={{ cursor: "pointer", margin: 0, display: "inline-flex", gap: 5, alignItems: "center", border: actions.includes(a.code) ? "1px solid var(--ok)" : "1px solid transparent" }}>
                  <input type="checkbox" checked={actions.includes(a.code)} onChange={() => toggle(a.code)} style={{ width: "auto", margin: 0 }} />{a.name}
                </label>
              ))}
            </div>
          ))}
        </fieldset>
        {(productId || dirty) && (
          <p style={{ margin: "10px 0 0", display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            {productId && <span className="pill">Produto: {prod.data ? `${prod.data.code} ${prod.data.name}` : `#${productId}`} <button type="button" className="lnk" aria-label="Tirar o filtro de produto" onClick={() => { setProductId(""); window.history.replaceState(null, "", "/admin/relatorios"); }} style={{ all: "unset", cursor: "pointer", marginLeft: 4 }}>×</button></span>}
            <button type="button" className="btn ghost small" onClick={clear}>Limpar filtros</button>
          </p>
        )}
      </div>

      {!res ? <Loading error={data.error || opts.error} loading={data.loading || opts.loading} /> : (
        <>
          <div className="grid4" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(170px,1fr))", gap: 12, marginBottom: 16 }}>
            <div className="card kpi"><span>Ações no período</span><b>{res.total}</b></div>
            <div className="card kpi"><span>Peças que entraram</span><b>{res.summary.pieces_in}</b></div>
            <div className="card kpi"><span>Peças que saíram</span><b>{res.summary.pieces_out}</b></div>
            <div className="card kpi"><span>Vendas</span><b>{brl(res.summary.sold_cents)}</b><small>{res.summary.sold_units} peça(s)</small></div>
          </div>
          {res.summary.per_action.length > 0 && (
            <p style={{ display: "flex", gap: 6, flexWrap: "wrap", margin: "0 0 14px" }}>
              {res.summary.per_action.map((a) => <button key={a.action} type="button" className="pill" style={{ border: 0, cursor: "pointer", font: "inherit", fontSize: ".78rem" }} onClick={() => setActions([a.action])} title="Ver só esta ação">{a.label}: <b>{a.count}</b></button>)}
            </p>
          )}
          <div className="card flush">
            {res.items.length ? (
              <div className="tablewrap"><table>
                <thead><tr><th>Quando</th><th>Ação</th><th>Produto</th><th>Canal</th><th className="n">Qtd</th><th className="n">Valor</th><th>Quem</th><th>Detalhes</th></tr></thead>
                <tbody>{res.items.map((r) => (
                  <tr key={r.id}>
                    <td className="muted small" style={{ whiteSpace: "nowrap" }}>{r.at_label}</td>
                    <td><span className={`pill ${r.kind === "catalog" ? "warn" : r.action === "stock.damage" ? "bad" : r.qty && r.qty > 0 && r.action !== "stock.rebalance" ? "ok" : ""}`}>{r.action_label}</span></td>
                    <td><a href={`/admin/produtos/${r.product_id}`} style={{ textDecoration: "underline" }}><b>{r.product}</b></a> <span className="muted small">{r.code}{r.option ? ` · ${r.option}` : ""}</span></td>
                    <td className="small">{r.channel_label}</td>
                    <td className="n" style={{ whiteSpace: "nowrap" }}>{r.qty === null ? "" : r.qty > 0 ? `+${r.qty}` : r.qty}</td>
                    <td className="n" style={{ whiteSpace: "nowrap" }}>{r.value_cents === null ? "" : brl(r.value_cents)}</td>
                    <td className="small">{r.user}</td>
                    <td className="small muted" style={{ maxWidth: 320 }}>{r.detail}</td>
                  </tr>))}</tbody></table></div>
            ) : <p className="empty" style={{ padding: "16px 18px" }}>Nenhuma ação com esses filtros. Tente um período maior ou limpe os filtros.</p>}
            <Pager total={res.total} page={page} size={size} options={SIZES} onPage={setPage} onSize={setSize} />
          </div>
          <p className="muted small">O arquivo baixado traz todas as linhas desses filtros (até 50 mil), não só esta página.</p>
        </>
      )}
    </>
  );
}
