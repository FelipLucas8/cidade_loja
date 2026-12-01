"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useFetch } from "@/lib/hooks";
import { MaskedInput } from "@/components/MaskedInput";
import { Head, Loading } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";

interface Rule { mode: "percent" | "fixed" | "all" | "none"; percent: number; fixed_qty: number; safety_qty: number }
interface Channel { channel: string; name: string; default: Rule; overrides: (Rule & { variant_id: number; label: string; sku: string })[] }

const MODES: Record<Rule["mode"], string> = { percent: "Uma porcentagem das peças", fixed: "Uma quantidade fixa por opção", all: "Tudo vai para o canal", none: "Nada vai para o canal" };

function describe(r: Rule) {
  const safety = r.safety_qty ? ` Sempre deixa ${r.safety_qty} peça(s) no balcão.` : "";
  if (r.mode === "percent") return `${r.percent}% das peças ficam disponíveis neste canal.${safety}`;
  if (r.mode === "fixed") return `Até ${r.fixed_qty} peça(s) de cada opção ficam disponíveis neste canal.${safety}`;
  if (r.mode === "all") return `Todas as peças ficam disponíveis neste canal.${safety}`;
  return "Nenhuma peça é oferecida neste canal.";
}

function RuleForm({ initial, onSave, label }: { initial: Rule; onSave: (r: Rule & { apply_to_existing: boolean }) => Promise<void>; label: string }) {
  const [r, setR] = useState(initial);
  const [apply, setApply] = useState(false);
  useEffect(() => setR(initial), [initial]);
  return (
    <form onSubmit={(e) => { e.preventDefault(); onSave({ ...r, apply_to_existing: apply }); }}>
      <div className="row" style={{ alignItems: "end" }}>
        <div style={{ flex: 2 }}><label>Quanto vai para o canal</label>
          <select value={r.mode} onChange={(e) => setR({ ...r, mode: e.target.value as Rule["mode"] })}>{Object.entries(MODES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
        {r.mode === "percent" && <div><label>Porcentagem (%)</label><MaskedInput mask="int" value={String(r.percent || "")} onValue={(v) => setR({ ...r, percent: Math.min(100, Number(v) || 0) })} /></div>}
        {r.mode === "fixed" && <div><label>Quantidade</label><MaskedInput mask="int" value={String(r.fixed_qty || "")} onValue={(v) => setR({ ...r, fixed_qty: Number(v) || 0 })} /></div>}
        {r.mode !== "none" && <div><label>Sempre guardar no balcão</label><MaskedInput mask="int" value={String(r.safety_qty || "")} onValue={(v) => setR({ ...r, safety_qty: Number(v) || 0 })} placeholder="0" /></div>}
      </div>
      <p className="muted small" style={{ margin: "8px 0" }}>{describe(r)}</p>
      <label style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 4 }}><input type="checkbox" style={{ width: "auto" }} checked={apply} onChange={(e) => setApply(e.target.checked)} />Aplicar também ao estoque que já existe (redistribui as peças agora)</label>
      <p><button className="btn" type="submit">{label}</button></p>
    </form>
  );
}

export default function Estoque() {
  const a = useFetch<{ channels: Channel[] }>("/admin/stock/allocation");
  const rec = useFetch<{ ok: boolean; problems: unknown[] }>("/admin/stock/reconcile");
  const act = useAction();
  if (!a.data) return <Loading error={a.error} loading={a.loading} />;
  return (
    <>
      <Head title="Estoque e canais" sub="Quanto de cada peça fica no balcão da loja física e quanto vai para a loja online." />
      <div className="card">
        <h2>Como funciona</h2>
        <p style={{ margin: 0 }}>O estoque de cada peça é dividido em dois baldes: <b>balcão</b> (loja física) e <b>online</b> (site). O site só vende o que está no balde online e o balcão só mexe no balde do balcão. Assim as duas vendas nunca disputam a mesma peça. Quando o balcão fica sem uma peça, o sistema puxa do online automaticamente.</p>
      </div>
      {a.data.channels.map((c) => (
        <div className="card" key={c.channel}>
          <h2>{c.name}: regra padrão</h2>
          <RuleForm label="Salvar regra" initial={c.default} onSave={async (r) => {
            if (await act(() => api(`/admin/stock/allocation/${c.channel}`, { method: "PUT", json: r }), "Regra salva.")) a.reload();
          }} />
          {c.overrides.length > 0 && (
            <>
              <h3 style={{ marginTop: 18 }}>Exceções por peça</h3>
              <ul className="list">
                {c.overrides.map((o) => (
                  <li key={o.variant_id}><span><b>{o.label}</b><br /><span className="muted small">{describe(o)}</span></span>
                    <button className="btn ghost small" onClick={async () => { if (await act(() => api(`/admin/stock/allocation/${c.channel}/variants/${o.variant_id}`, { method: "DELETE" }), "Exceção removida.")) a.reload(); }}>Voltar ao padrão</button></li>
                ))}
              </ul>
            </>
          )}
          <p className="tabs-note">Para criar uma exceção, use <b>Mover entre canais</b> na página do produto ou a API <code>/stock/allocation/{c.channel}/variants/&#123;id&#125;</code>.</p>
        </div>
      ))}
      <div className="card">
        <h2>Conferência do estoque</h2>
        {rec.data ? (rec.data.ok ? <p style={{ margin: 0 }}><span className="pill ok">tudo certo</span> O saldo de cada peça bate com o histórico de movimentos.</p> : <p style={{ margin: 0 }}><span className="pill bad">atenção</span> {rec.data.problems.length} peça(s) com saldo diferente do histórico. Veja o arquivo <code>docs/06-operacao.md</code>.</p>) : <p className="muted">Conferindo…</p>}
      </div>
    </>
  );
}
