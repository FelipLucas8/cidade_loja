"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { brl, dt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { Bars, Head, Loading, Thumb } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";
import { useMe } from "@/lib/me";

interface Dash {
  days: number; kpi: { products: number; pieces: number; cost_cents: number; value_cents: number }; potential_cents: number; out_of_stock: number;
  alerts: { product_id: number; name: string; label: string; qty: number; min_qty: number }[];
  by_category: { name: string; value: number }[]; revenue_cents: number; profit_cents: number; units: number; tickets: number;
  growth_pct: number | null; margin_pct: number | null; series: { label: string; value: number }[];
  top: { product_id: number; name: string; photo: string; qty: number; revenue: number }[];
  dead: { product_id: number; name: string; photo: string; pieces: number; tied_cents: number }[];
  channels: { name: string; value: number }[]; orders: { waiting_payment: number; to_ship: number };
  recent?: { product_id: number; name: string; label: string; reason: string; note: string; delta: number; created_at: string }[];
}
interface Check { done: number; total: number; next: { title: string } | null }

export default function Painel() {
  const { platform } = useMe();
  const [days, setDays] = useState(30);
  const d = useFetch<Dash>(`/admin/dashboard?days=${days}`);
  const c = useFetch<Check>(platform ? "/admin/checklist" : null);
  const act = useAction();
  const [busy, setBusy] = useState(false);

  async function demo(add: boolean) {
    if (!add && !confirm("Apagar os produtos de exemplo? Seus produtos reais não são mexidos.")) return;
    setBusy(true);
    await act(() => api("/admin/demo", { method: add ? "POST" : "DELETE" }), add ? "Produtos de exemplo carregados." : "Exemplos apagados.");
    setBusy(false); d.reload(); c.reload();
  }
  if (!d.data) return <Loading error={d.error} loading={d.loading} />;
  const x = d.data;
  const top = Math.max(1, ...x.channels.map((k) => k.value));
  const topc = Math.max(1, ...x.by_category.map((k) => k.value));
  return (
    <>
      <Head title="Painel" sub={`Números dos últimos ${x.days} dias.`}>
        <select aria-label="Período" value={days} onChange={(e) => setDays(Number(e.target.value))} style={{ width: "auto" }}>
          <option value={7}>7 dias</option><option value={30}>30 dias</option><option value={90}>90 dias</option>
        </select>
        <a className="btn ghost" href="/admin/vendas">Registrar venda</a>
        <a className="btn" href="/admin/produtos/novo">Cadastrar produto</a>
      </Head>
      {platform && (x.orders.waiting_payment > 0 || x.orders.to_ship > 0) && (
        <div className="banner" style={{ borderColor: "#c9b27a" }}>
          <div><b>{x.orders.waiting_payment} aguardando pagamento e {x.orders.to_ship} para separar.</b> <span className="muted">Confirme pagamentos e avance as etapas.</span></div>
          <a className="btn small" href="/admin/pedidos">Ver pedidos</a>
        </div>
      )}
      {c.data && c.data.done < c.data.total && (
        <div className="card"><div className="row" style={{ alignItems: "center" }}>
          <div style={{ flex: 3 }}>
            <b>Primeiros passos: {c.data.done} de {c.data.total}</b>
            <div className="progress"><i style={{ width: `${Math.round((c.data.done / c.data.total) * 100)}%` }} /></div>
            <span className="muted small">Próximo: {c.data.next?.title}</span>
          </div>
          <a className="btn ghost" href="/admin/comecar">Ver o passo a passo</a>
        </div></div>
      )}
      {!x.kpi.products ? (
        <div className="card">
          <h2>Seu estoque está vazio</h2>
          <p className="muted">Cadastre seus produtos reais ou carregue alguns exemplos para ver o painel funcionando.</p>
          <p><a className="btn" href="/admin/produtos/novo">Cadastrar o primeiro produto</a>{" "}
            {platform && <button className={`btn ghost${busy ? " is-busy" : ""}`} onClick={() => demo(true)}>Carregar produtos de exemplo</button>}</p>
        </div>
      ) : (
        <>
          <div className="grid g4" style={{ marginBottom: 16 }}>
            <div className="card kpi"><span>Vendas no período</span><b>{brl(x.revenue_cents)}</b><small>{x.growth_pct != null ? <><span className={x.growth_pct >= 0 ? "up" : "down"}>{x.growth_pct > 0 ? "+" : ""}{x.growth_pct}%</span> sobre os {x.days} dias anteriores</> : `${x.units} peça(s) vendida(s)`}</small></div>
            <div className="card kpi"><span>Lucro estimado</span><b>{brl(x.profit_cents)}</b><small>{x.margin_pct != null ? `margem de ${x.margin_pct}%` : "informe o custo dos produtos"}</small></div>
            <div className="card kpi"><span>Dinheiro no estoque</span><b>{brl(x.kpi.value_cents)}</b><small>{x.kpi.pieces} peça(s) · lucro potencial {brl(x.potential_cents)}</small></div>
            <div className="card kpi"><span>Precisa de atenção</span><b>{x.alerts.length}</b><small>{x.out_of_stock} produto(s) esgotado(s)</small></div>
          </div>
          <div className="grid g2">
            <div className="card" style={{ gridColumn: "1/-1" }}>
              <h2>Vendas por dia</h2><Bars series={x.series} />
              <p className="tabs-note" style={{ margin: "6px 0 0" }}>{x.tickets} venda(s) e {x.units} peça(s) em {x.days} dias. Passe o mouse numa barra para ver o valor.</p>
            </div>
            <div className="card"><h2>Mais vendidos</h2>
              {x.top.length ? <ul className="list">{x.top.map((t) => <li key={t.product_id}><span className="withthumb"><Thumb src={t.photo} /><a href={`/admin/produtos/${t.product_id}`}>{t.name}</a></span><span className="muted small">{t.qty} un · {brl(t.revenue)}</span></li>)}</ul> : <p className="empty">Ainda sem vendas neste período. Registre uma venda para ver o ranking.</p>}
            </div>
            <div className="card"><h2>Parado há mais de 14 dias</h2>
              {x.dead.length ? <><ul className="list">{x.dead.map((t) => <li key={t.product_id}><span className="withthumb"><Thumb src={t.photo} /><span><a href={`/admin/produtos/${t.product_id}`}>{t.name}</a><br /><span className="muted small">{t.pieces} peça(s) sem venda</span></span></span><span className="small"><b>{brl(t.tied_cents)}</b><br /><span className="muted">parados</span></span></li>)}</ul><p className="tabs-note" style={{ margin: "8px 0 0" }}>Valor a preço de custo. Pense em promoção para soltar esse dinheiro.</p></> : <p className="empty">Nenhum produto parado. Tudo que entrou está girando.</p>}
            </div>
            <div className="card flush" style={{ gridColumn: "1/-1" }}><h2>Alertas de reposição</h2>
              {x.alerts.length ? (
                <div className="tablewrap"><table><thead><tr><th>Produto</th><th>Opção</th><th>Estoque</th><th>Mínimo</th></tr></thead><tbody>
                  {x.alerts.map((a, i) => <tr key={i}><td><a href={`/admin/produtos/${a.product_id}`}>{a.name}</a></td><td>{a.label}</td><td>{a.qty === 0 ? <span className="pill bad">esgotado</span> : <span className="pill warn">{a.qty} restante{a.qty > 1 ? "s" : ""}</span>}</td><td className="muted">{a.min_qty}</td></tr>)}
                </tbody></table></div>
              ) : <p className="empty" style={{ padding: "6px 18px 16px" }}>Nada acabando. O alerta aparece quando uma opção chega ao mínimo.</p>}
            </div>
            <div className="card"><h2>Vendas por canal</h2>
              {x.channels.length ? x.channels.map((k) => <div className="hbar" key={k.name}><span>{k.name}</span><i style={{ width: `${Math.round((k.value / top) * 100)}%` }} /><span>{brl(k.value)}</span></div>) : <p className="empty">Sem vendas no período.</p>}
            </div>
            <div className="card"><h2>Estoque por categoria</h2>
              {x.by_category.length ? x.by_category.map((k) => <div className="hbar" key={k.name}><span>{k.name}</span><i style={{ width: `${Math.round((k.value / topc) * 100)}%` }} /><span>{brl(k.value)}</span></div>) : <p className="empty">Sem estoque cadastrado.</p>}
            </div>
          </div>
          <p className="muted small">Os números usam o preço e o custo da hora de cada venda. Sem o custo cadastrado, o lucro aparece igual à venda.{" "}
            {platform && <><button className="btn ghost small" disabled={busy} onClick={() => demo(true)}>Carregar produtos de exemplo</button>{" "}
            <button className="btn ghost small" disabled={busy} onClick={() => demo(false)}>Apagar exemplos</button></>}</p>
        </>
      )}
    </>
  );
}
