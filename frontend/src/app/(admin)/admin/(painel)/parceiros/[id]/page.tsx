"use client";
import { use, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { brl, moneyField, parseMoney, phoneFmt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { MaskedInput } from "@/components/MaskedInput";
import { Head, Loading } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";
import { StatementView, type Statement } from "@/components/admin/Statement";
import type { Partner } from "../page";

export default function Parceira({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const p = useFetch<Partner>(`/admin/partners/${id}`);
  const st = useFetch<Statement>(`/admin/partners/${id}/statement`);
  const act = useAction();
  const [f, setF] = useState<{ plan: string; fee: string; online: string; commission: string; billing: string; buyer: boolean } | null>(null);
  const [pw, setPw] = useState<{ email: string; password: string } | null>(null);

  useEffect(() => {
    const d = p.data;
    if (d) setF({ plan: d.plan, fee: moneyField(d.monthly_fee_cents, true), online: d.online_percent ? String(d.online_percent) : "", commission: d.commission_percent ? String(d.commission_percent) : "", billing: d.billing_status, buyer: d.share_buyer_for_invoice });
  }, [p.data]);
  if (!p.data || !f) return <Loading error={p.error} loading={p.loading} />;
  const d = p.data;
  const num = (s: string) => Number(s.replace(",", ".")) || 0;
  const reload = () => { p.reload(); st.reload(); };

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (await act(() => api(`/admin/partners/${id}`, { method: "PATCH", json: {
      plan: f!.plan, monthly_fee_cents: parseMoney(f!.fee), billing_status: f!.billing, share_buyer_for_invoice: f!.buyer,
      online_percent: f!.plan === "commission" ? num(f!.online) : 0, commission_percent: f!.plan === "commission" ? num(f!.commission) : 0,
    } }), "Contrato salvo.")) reload();
  }
  return (
    <>
      <Head title={d.name} sub={`${d.owner_name} · ${d.owner_email}${d.whatsapp ? ` · ${phoneFmt(d.whatsapp)}` : ""}`}>
        <a className="btn ghost" href="/admin/parceiros">Voltar</a>
        <button className="btn ghost" onClick={async () => {
          if (!confirm("Gerar uma senha nova? A atual deixa de funcionar.")) return;
          try { setPw(await api(`/admin/partners/${id}/new-password`, { method: "POST" })); } catch (e) { await act(async () => { throw e; }); }
        }}>Gerar nova senha</button>
        <button className={`btn ${d.status === "active" ? "ghost danger" : ""}`} onClick={async () => {
          const pause = d.status === "active";
          if (pause && !confirm("Pausar essa loja? As peças dela saem do site e o dono perde o acesso até você reativar.")) return;
          if (await act(() => api(`/admin/partners/${id}`, { method: "PATCH", json: { status: pause ? "suspended" : "active" } }), pause ? "Loja pausada." : "Loja reativada.")) reload();
        }}>{d.status === "active" ? "Pausar loja" : "Reativar loja"}</button>
      </Head>
      {pw && <div className="card" style={{ borderColor: "var(--accent)" }}><p style={{ margin: 0 }}>Nova senha de <b>{pw.email}</b>: <code style={{ fontSize: 18 }}>{pw.password}</code><br /><span className="muted small">Ela aparece só agora. Envie ao dono da loja.</span></p></div>}
      <form className="card" onSubmit={save}>
        <h2>Contrato</h2>
        <div className="row">
          <div><label htmlFor="cp">Plano</label><select id="cp" value={f.plan} onChange={(e) => setF({ ...f, plan: e.target.value })}><option value="commission">Com comissão por venda</option><option value="subscription">Só mensalidade</option></select></div>
          <div><label htmlFor="cf">Mensalidade (R$)</label><MaskedInput mask="money" id="cf" value={f.fee} onValue={(v) => setF({ ...f, fee: v })} placeholder="grátis" /></div>
          <div><label htmlFor="cb">Cobrança</label><select id="cb" value={f.billing} onChange={(e) => setF({ ...f, billing: e.target.value })}><option value="trial">Período de teste</option><option value="ok">Em dia</option><option value="overdue">Em atraso</option></select></div>
        </div>
        {f.plan === "commission" && (
          <div className="row">
            <div><label htmlFor="co">Estoque no site (%)</label><input id="co" required inputMode="decimal" value={f.online} onChange={(e) => setF({ ...f, online: e.target.value })} /></div>
            <div><label htmlFor="cc">Comissão por venda (%)</label><input id="cc" required inputMode="decimal" value={f.commission} onChange={(e) => setF({ ...f, commission: e.target.value })} /></div>
          </div>
        )}
        <p className="muted small">Mudar a porcentagem vale para as peças que entrarem de agora em diante. O estoque que já está dividido não muda sozinho; a loja pode redistribuir em &quot;Estoque e canais&quot;. Pedidos já feitos mantêm a comissão combinada na hora da compra.</p>
        <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" style={{ width: "auto" }} checked={f.buyer} onChange={(e) => setF({ ...f, buyer: e.target.checked })} />Mostrar nome e endereço do comprador à loja (só para ela emitir a nota fiscal)</label>
        <p className="muted small">Desligado, a loja não sabe quem comprou e você precisa passar os dados do comprador a ela para a nota. Ligado, ela vê nome e endereço, nunca o telefone.</p>
        <p style={{ marginBottom: 0 }}><button className="btn" type="submit">Salvar contrato</button></p>
      </form>
      <div className="grid g4" style={{ margin: "16px 0" }}>
        <div className="card kpi"><span>Produtos ativos</span><b>{d.products}</b><small>{d.online_pieces} peça(s) à venda no site</small></div>
        <div className="card kpi"><span>CNPJ da loja</span><b style={{ fontSize: 16 }}>{d.doc || "não informado"}</b><small>{d.doc ? "usado para conferir as notas" : "a loja informa em Dados da loja"}</small></div>
        <div className="card kpi"><span>Endereço</span><b style={{ fontSize: 14 }}>{d.address || "não informado"}</b><small>onde você retira as peças</small></div>
        <div className="card kpi"><span>Total vendido</span><b>{brl(d.gross_cents)}</b><small>comissão {brl(d.fee_cents)}</small></div>
      </div>
      {st.data && <StatementView s={st.data} reload={reload} onPayout={async (reference) => { await act(() => api(`/admin/partners/${id}/payout`, { method: "POST", json: { reference } }), "Repasse registrado."); reload(); }} />}
    </>
  );
}
