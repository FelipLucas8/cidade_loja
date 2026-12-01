"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { brl, parseMoney } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { MaskedInput } from "@/components/MaskedInput";
import { Head, Loading } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";

export interface Partner {
  id: number; name: string; status: string; plan: string; plan_name: string; monthly_fee_cents: number; billing_status: string; billing_name: string; share_buyer_for_invoice: boolean;
  commission_percent: number; online_mode: string; online_percent: number; owner_email: string; owner_name: string; whatsapp: string; address: string; doc: string;
  products: number; online_pieces: number; gross_cents: number; fee_cents: number; net_cents: number; released_cents: number; paid_out_cents: number; in_progress_cents: number;
}
interface Res { items: Partner[]; totals: { gross_cents: number; fee_cents: number; released_cents: number; in_progress_cents: number } }
interface Created { partner: Partner; login: { email: string; password: string | null; existing_user: boolean } }

export default function Parceiros() {
  const r = useFetch<Res>("/admin/partners");
  const act = useAction();
  const [f, setF] = useState({ store_name: "", owner_name: "", email: "", plan: "commission", fee: "", online: "", commission: "" });
  const [made, setMade] = useState<Created | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF((o) => ({ ...o, [k]: e.target.value }));

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    let res: Created | null = null;
    const ok = await act(async () => {
      res = await api<Created>("/admin/partners", { method: "POST", json: {
        store_name: f.store_name, owner_name: f.owner_name, email: f.email, plan: f.plan, monthly_fee_cents: parseMoney(f.fee),
        online_percent: f.plan === "commission" ? Number(f.online.replace(",", ".")) || 0 : 0, commission_percent: f.plan === "commission" ? Number(f.commission.replace(",", ".")) || 0 : 0,
      } });
    }, "Loja parceira criada.");
    setBusy(false);
    if (ok && res) { setMade(res); setF({ store_name: "", owner_name: "", email: "", plan: f.plan, fee: "", online: "", commission: "" }); r.reload(); }
  }
  if (!r.data) return <Loading error={r.error} loading={r.loading} />;
  const t = r.data.totals;
  return (
    <>
      <Head title="Lojas parceiras" sub="Comércios que usam o sistema de estoque. Os clientes sempre veem a Cidade Loja." />
      <div className="grid g4" style={{ marginBottom: 16 }}>
        <div className="card kpi"><span>Parceiras</span><b>{r.data.items.length}</b><small>{r.data.items.filter((p) => p.status === "active").length} ativa(s)</small></div>
        <div className="card kpi"><span>Vendido pelas parceiras</span><b>{brl(t.gross_cents)}</b><small>pelo site, sem pedidos cancelados</small></div>
        <div className="card kpi"><span>Sua comissão</span><b>{brl(t.fee_cents)}</b><small>sobre essas vendas</small></div>
        <div className="card kpi"><span>A repassar</span><b>{brl(t.released_cents)}</b><small>mais {brl(t.in_progress_cents)} em andamento</small></div>
      </div>
      {made && (
        <div className="card" style={{ borderColor: "var(--accent)" }}>
          <h2>Loja criada: {made.partner.name}</h2>
          {made.login.password ? (
            <>
              <p style={{ marginTop: 0 }}>Envie estes dados de acesso ao dono da loja. <b>A senha aparece só agora</b>; depois você só consegue gerar uma nova.</p>
              <p><b>Endereço do painel:</b> o mesmo do seu painel, em /admin/entrar<br /><b>E-mail:</b> {made.login.email}<br /><b>Senha temporária:</b> <code style={{ fontSize: 18 }}>{made.login.password}</code></p>
              <p className="muted small" style={{ marginBottom: 0 }}>Peça para ele trocar a senha no primeiro acesso (menu Dados da loja).</p>
            </>
          ) : <p style={{ marginTop: 0 }}>O e-mail {made.login.email} já tinha acesso ao sistema e agora também entra nesta loja, com a senha que já usa.</p>}
          <p style={{ marginBottom: 0 }}><button className="btn ghost small" onClick={() => setMade(null)}>Fechar</button></p>
        </div>
      )}
      <div className="card flush">
        <div className="tablewrap"><table>
          <thead><tr><th>Loja</th><th>Plano</th><th className="n">No site</th><th className="n">Comissão</th><th className="n">A repassar</th><th>Situação</th></tr></thead>
          <tbody>
            {r.data.items.length === 0 && <tr><td colSpan={6}><p className="empty">Nenhuma loja parceira ainda. Crie a primeira abaixo.</p></td></tr>}
            {r.data.items.map((p) => (
              <tr key={p.id}>
                <td><a href={`/admin/parceiros/${p.id}`}><b>{p.name}</b></a><br /><span className="muted small">{p.owner_name} · {p.owner_email}</span></td>
                <td>{p.plan_name}{p.monthly_fee_cents ? <><br /><span className="muted small">{brl(p.monthly_fee_cents)}/mês</span></> : null}</td>
                <td className="n">{p.online_mode === "percent" ? `${p.online_percent}%` : "—"}<br /><span className="muted small">{p.online_pieces} peça(s)</span></td>
                <td className="n">{p.commission_percent ? `${p.commission_percent}%` : "—"}</td>
                <td className="n">{brl(p.released_cents)}</td>
                <td><span className={`pill ${p.status === "active" ? "ok" : "bad"}`}>{p.status === "active" ? "Ativa" : "Pausada"}</span> <span className={`pill ${p.billing_status === "overdue" ? "bad" : p.billing_status === "trial" ? "warn" : ""}`}>{p.billing_name}</span></td>
              </tr>))}
          </tbody></table></div>
      </div>
      <form className="card" onSubmit={create}>
        <h2>Nova loja parceira</h2>
        <div className="row">
          <div><label htmlFor="ns">Nome da loja</label><input id="ns" required maxLength={80} value={f.store_name} onChange={set("store_name")} /></div>
          <div><label htmlFor="no">Nome do dono</label><input id="no" required maxLength={80} value={f.owner_name} onChange={set("owner_name")} /></div>
          <div><label htmlFor="ne">E-mail de acesso</label><input id="ne" required type="email" maxLength={120} value={f.email} onChange={set("email")} /></div>
        </div>
        <div className="row">
          <div><label htmlFor="np">Plano</label><select id="np" value={f.plan} onChange={set("plan")}><option value="commission">Grátis ou mensalidade baixa, com comissão por venda</option><option value="subscription">Só mensalidade (nada vai para o site)</option></select></div>
          <div><label htmlFor="nf">Mensalidade (R$)</label><MaskedInput mask="money" id="nf" value={f.fee} onValue={(v) => setF((o) => ({ ...o, fee: v }))} placeholder="grátis" /></div>
          {f.plan === "commission" && <>
            <div><label htmlFor="nn">Estoque no site (%)</label><input id="nn" required inputMode="decimal" placeholder="ex.: 30" value={f.online} onChange={set("online")} /></div>
            <div><label htmlFor="nc">Comissão por venda (%)</label><input id="nc" required inputMode="decimal" placeholder="ex.: 15" value={f.commission} onChange={set("commission")} /></div>
          </>}
        </div>
        <p className="muted small">{f.plan === "commission" ? "Só essa parte do estoque novo vai para o site. O resto fica garantido para o balcão da loja. Os valores acima são só exemplos; combine o que fizer sentido com cada loja." : "Com a mensalidade, a loja usa o sistema de estoque e nenhuma peça dela aparece no site."}</p>
        <p style={{ marginBottom: 0 }}><button className={`btn${busy ? " is-busy" : ""}`} type="submit">Criar loja parceira</button></p>
      </form>
    </>
  );
}
