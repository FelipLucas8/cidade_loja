"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { dt, phoneFmt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { waUrl } from "@/lib/whatsapp";
import { Head, Loading } from "@/components/admin/ui";
import { useAction } from "@/components/admin/Toast";
import { MaskedInput } from "@/components/MaskedInput";
import { Pager, usePageSize } from "@/components/admin/Pager";

interface Overview { mode: "manual" | "meta"; meta_wanted: boolean; meta_ready: boolean; support_phone: string; support_phone_pretty: string; public_url: string; template_name: string; template_text: string; template_lang: string; pending_purchase: number; failed_purchase: number; pending_promo: number; contacts: number; promo_gap_days: number }
interface Msg { id: number; kind: string; campaign_id: number | null; phone: string; phone_pretty: string; name: string; body: string; status: string; attempts: number; error: string; created_at: string; sent_at: string | null }
interface Msgs { items: Msg[]; total: number }
interface Contact { id: number; name: string; phone: string; phone_pretty: string; opted_in: boolean; source: string; segment: string; opted_in_at: string | null; opted_out_at: string | null }
interface Contacts { items: Contact[]; total: number; opted_in: number }
interface Camp { id: number; title: string; body: string; segment: string; created_at: string; total: number; sent: number; pending: number; ignored: number }

const STATUS: Record<string, [string, string]> = { pendente: ["Para enviar", "warn"], enviada: ["Enviada", "ok"], falhou: ["Falhou", "bad"], ignorada: ["Ignorada", ""] };
const SOURCE: Record<string, string> = { compra: "Marcou ao comprar", pedido: "Aceitou no pedido", loja: "Anotado pela loja" };
const SEG: Record<string, string> = { quente: "Quente", morno: "Morno", frio: "Frio" };
const SEG_PILL: Record<string, string> = { quente: "pill hot", morno: "pill warn", frio: "pill cold" };
const SIZES = [25, 50, 100];
const TABS: [string, string][] = [["compras", "Mensagem de compra"], ["promocoes", "Promoções"], ["contatos", "Contatos"]];

function Status({ s }: { s: string }) {
  const [t, c] = STATUS[s] ?? [s, ""];
  return <span className={`pill ${c}`}>{t}</span>;
}

/** Botão que abre a conversa no WhatsApp com a mensagem pronta e já marca como enviada. */
function SendButton({ m, onDone }: { m: Msg; onDone: () => void }) {
  const act = useAction();
  const mark = (status: string, ok?: string) => act(() => api(`/admin/whatsapp/messages/${m.id}/status`, { json: { status } }), ok).then((x) => x && onDone());
  return (
    <span style={{ display: "inline-flex", gap: 6, flexWrap: "wrap" }}>
      {m.status !== "ignorada" && <a className="btn wa small" href={waUrl(m.phone, m.body)} target="_blank" rel="noopener noreferrer" onClick={() => { if (m.status !== "enviada") setTimeout(() => mark("enviada"), 400); }}>{m.status === "enviada" ? "Abrir de novo" : "Enviar pelo WhatsApp"}</a>}
      {m.status === "pendente" && <button type="button" className="btn ghost small" onClick={() => mark("ignorada")}>Pular</button>}
      {(m.status === "falhou" || m.status === "ignorada") && m.kind === "compra" && <button type="button" className="btn ghost small" onClick={() => mark("pendente", "Voltou para a fila.")}>Voltar para a fila</button>}
    </span>
  );
}

function MsgList({ items, onDone, empty }: { items: Msg[]; onDone: () => void; empty: string }) {
  if (!items.length) return <p className="empty">{empty}</p>;
  return (
    <ul className="list" style={{ margin: 0 }}>
      {items.map((m) => (
        <li key={m.id} style={{ alignItems: "flex-start", flexWrap: "wrap", gap: 8 }}>
          <span style={{ flex: "1 1 260px", minWidth: 0 }}>
            <b>{m.name}</b> <span className="muted small">{m.phone_pretty}</span> <Status s={m.status} /><br />
            <span className="muted small">{dt(m.sent_at ?? m.created_at)}{m.error ? ` · ${m.error}` : ""}</span>
            <details><summary className="small" style={{ cursor: "pointer" }}>Ver mensagem</summary><p className="small" style={{ whiteSpace: "pre-wrap", margin: "6px 0 0", maxWidth: "62ch" }}>{m.body}</p></details>
          </span>
          <SendButton m={m} onDone={onDone} />
        </li>))}
    </ul>
  );
}

function Compras({ ov, reloadOv }: { ov: Overview; reloadOv: () => void }) {
  const act = useAction();
  const [status, setStatus] = useState("pendente");
  const [size, setSize] = usePageSize("whatsapp", 25, SIZES);
  const [page, setPage] = useState(1);
  useEffect(() => setPage(1), [status, size]);
  const r = useFetch<Msgs>(`/admin/whatsapp/messages?kind=compra${status ? `&status=${status}` : ""}&limit=${size}&offset=${(page - 1) * size}`);
  const done = () => { r.reload(); reloadOv(); };
  return (
    <>
      <div className="card">
        <h2 style={{ marginTop: 0 }}>Mensagem que sai quando o cliente compra</h2>
        <p className="muted" style={{ maxWidth: "70ch" }}>Agradece a compra e manda o link de acompanhamento. É a única mensagem automática: toda atualização (pagamento, separação, entrega) aparece no link, então você não paga por novas mensagens.</p>
        {ov.mode === "meta" ? (
          <p><span className="pill ok">Envio automático ligado</span> As mensagens saem sozinhas, logo depois da compra, pelo número de acompanhamento. Se algo falhar, o sistema tenta de novo até 3 vezes.</p>
        ) : (
          <p><span className="pill warn">Envio manual</span> {ov.meta_wanted ? "O envio automático está pedido no arquivo .env, mas faltam o token ou o número. " : ""}Cada compra cai na lista abaixo. Toque em &quot;Enviar pelo WhatsApp&quot; e confirme o envio no aplicativo.</p>
        )}
        {ov.meta_ready && <button type="button" className="btn ghost small" onClick={async () => { if (await act(() => api("/admin/whatsapp/send-now", { method: "POST" }), "Envio tentado agora.")) done(); }}>Tentar enviar agora</button>}
        {!ov.public_url && <p className="notice bad" style={{ marginTop: 12 }}>O endereço do site está vazio, então o link do pedido sai incompleto. Preencha em <a href="/admin/config">Configurações</a>.</p>}
      </div>
      <div className="tabs" style={{ margin: "16px 0 10px" }}>
        {[["pendente", `Para enviar${ov.pending_purchase ? ` (${ov.pending_purchase})` : ""}`], ["enviada", "Enviadas"], ["falhou", `Falharam${ov.failed_purchase ? ` (${ov.failed_purchase})` : ""}`], ["", "Todas"]].map(([k, l]) => (
          <a key={k} href="#" className={status === k ? "on" : ""} onClick={(e) => { e.preventDefault(); setStatus(k); }}>{l}</a>))}
      </div>
      <div className="card flush" style={{ padding: 14 }}>
        {!r.data ? <Loading error={r.error} loading={r.loading} /> : <MsgList items={r.data.items} onDone={done} empty={status === "pendente" ? "Nenhuma mensagem esperando. Quando alguém comprar, ela aparece aqui." : "Nada por aqui."} />}
        {r.data && <Pager total={r.data.total} page={page} size={size} options={SIZES} onPage={setPage} onSize={setSize} />}
      </div>
      <details className="card" style={{ marginTop: 16 }}>
        <summary style={{ cursor: "pointer", fontWeight: 600 }}>Como ligar o envio automático (opcional)</summary>
        <ol className="small" style={{ maxWidth: "75ch", lineHeight: 1.6 }}>
          <li>Crie uma conta na <b>WhatsApp Business Platform</b> (Meta) com um número <b>só para acompanhamento</b>. Esse número não pode ser o mesmo do atendimento e das promoções.</li>
          <li>Na Meta, cadastre um modelo de mensagem da categoria <b>Utilidade</b>, em português do Brasil, com o nome <code>{ov.template_name}</code> e este texto:</li>
        </ol>
        <pre className="small" style={{ whiteSpace: "pre-wrap", background: "#f6f5f0", padding: 12, borderRadius: 8, maxWidth: "75ch" }}>{ov.template_text}</pre>
        <p className="small muted" style={{ maxWidth: "75ch" }}>As variáveis são: 1 nome, 2 loja, 3 número do pedido, 4 link, 5 WhatsApp de atendimento. Depois da aprovação, no arquivo <code>.env</code> do seu computador (só você mexe nele) coloque: <code>WHATSAPP_MODE=meta</code>, <code>WHATSAPP_PHONE_ID=</code> e <code>WHATSAPP_TOKEN=</code>, e reinicie o sistema. O token nunca aparece nesta tela.</p>
      </details>
    </>
  );
}

function Promocoes({ ov, reloadOv }: { ov: Overview; reloadOv: () => void }) {
  const act = useAction();
  const camps = useFetch<Camp[]>("/admin/whatsapp/campaigns");
  const contacts = useFetch<Contacts>("/admin/whatsapp/contacts?only_in=true");
  const [f, setF] = useState({ title: "", body: "", segment: "todos" });
  const [res, setRes] = useState("");
  const [open, setOpen] = useState<number | null>(null);
  const sample = f.body.replace(/\{nome\}/g, "Maria").replace(/\{loja\}/g, "sua loja").replace(/\{link\}/g, ov.public_url || "https://…");
  const reload = () => { camps.reload(); reloadOv(); };
  const cnt = (s: string) => (contacts.data?.items ?? []).filter((c) => s === "todos" || c.segment === s).length;

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setRes("");
    try {
      const r = await api<{ id: number; recipients: number; skipped_recent: number; skipped_segment: number }>("/admin/whatsapp/campaigns", { json: f });
      setRes(r.recipients ? `Lista criada com ${r.recipients} cliente(s).${r.skipped_recent ? ` ${r.skipped_recent} ficaram de fora porque receberam promoção há menos de ${ov.promo_gap_days} dias.` : ""}` : `Ninguém entrou na lista.${r.skipped_recent ? ` ${r.skipped_recent} receberam promoção há menos de ${ov.promo_gap_days} dias.` : " Confira se há clientes que aceitaram receber nesse grupo."}`);
      setF({ title: "", body: "", segment: "todos" });
      setOpen(r.id);
      reload();
    } catch (ex) { setRes((ex as Error).message); }
  }

  return (
    <>
      <div className="grid g2" style={{ alignItems: "start" }}>
        <form className="card" onSubmit={create}>
          <h2 style={{ marginTop: 0 }}>Nova promoção</h2>
          <p className="muted small" style={{ marginTop: 0 }}>A promoção sai do seu WhatsApp de atendimento{ov.support_phone_pretty ? `, o número ${ov.support_phone_pretty}` : ""}, uma conversa por vez, só para quem aceitou receber.</p>
          {!ov.support_phone && <p className="notice bad">Preencha o WhatsApp da loja em <a href="/admin/config">Configurações</a>: é o número que os clientes vão reconhecer.</p>}
          <label htmlFor="pt">Nome da campanha (só para você)</label>
          <input id="pt" value={f.title} maxLength={80} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder="Ex.: Liquidação de verão" required />
          <label htmlFor="ps">Para quem</label>
          <select id="ps" value={f.segment} onChange={(e) => setF({ ...f, segment: e.target.value })}>
            <option value="todos">Todos que aceitaram ({cnt("todos")})</option>
            <option value="quente">Clientes quentes ({cnt("quente")})</option>
            <option value="morno">Clientes mornos ({cnt("morno")})</option>
            <option value="frio">Clientes frios ({cnt("frio")})</option>
          </select>
          <label htmlFor="pb">Mensagem</label>
          <textarea id="pb" rows={6} value={f.body} maxLength={900} onChange={(e) => setF({ ...f, body: e.target.value })} placeholder="Oi, {nome}! Esta semana tem 20% de desconto na {loja}. Veja: {link}" required />
          <p className="muted small" style={{ margin: "4px 0 0" }}>
            Troque automaticamente: <button type="button" className="btn ghost small" onClick={() => setF({ ...f, body: f.body + "{nome}" })}>{"{nome}"}</button>{" "}
            <button type="button" className="btn ghost small" onClick={() => setF({ ...f, body: f.body + "{loja}" })}>{"{loja}"}</button>{" "}
            <button type="button" className="btn ghost small" onClick={() => setF({ ...f, body: f.body + "{link}" })}>{"{link}"}</button> · {f.body.length}/900
          </p>
          {f.body.trim().length >= 10 && <div className="small" style={{ background: "#e9f7ee", borderRadius: 10, padding: "10px 12px", marginTop: 10, whiteSpace: "pre-wrap" }}>{sample}{!/sair/i.test(sample) && `\n\nPara não receber mais promoções, responda SAIR.`}</div>}
          <p className="muted small">O aviso &quot;responda SAIR&quot; é incluído sozinho. Quem já recebeu promoção há menos de {ov.promo_gap_days} dias fica de fora, para ninguém ser incomodado.</p>
          {res && <p className="notice" role="status">{res}</p>}
          <button className="btn" type="submit">Criar lista de envio</button>
        </form>
        <div className="card">
          <h2 style={{ marginTop: 0 }}>Como enviar sem ser bloqueado</h2>
          <ul className="small" style={{ lineHeight: 1.65, paddingLeft: 18, margin: 0 }}>
            <li>Envie só para quem aceitou. Aqui só entram esses clientes.</li>
            <li>Mande aos poucos, uns 20 a 30 por dia. Cada clique abre a conversa com a mensagem pronta; você confirma o envio no aplicativo.</li>
            <li>Evite mais de uma promoção por semana para o mesmo cliente. O sistema já respeita isso.</li>
            <li>Quem responder SAIR: abra Contatos e toque em &quot;Tirar da lista&quot;. Ele não entra mais em nenhuma campanha.</li>
            <li>Se muita gente bloquear seu número, o WhatsApp pode limitar a conta. Mensagem boa e rara funciona melhor que mensagem todo dia.</li>
          </ul>
        </div>
      </div>
      <h2 style={{ margin: "22px 0 8px" }}>Suas campanhas</h2>
      {!camps.data ? <Loading error={camps.error} loading={camps.loading} /> : camps.data.length === 0 ? <div className="card"><p className="empty">Nenhuma campanha ainda. Crie a primeira ao lado.</p></div> : camps.data.map((c) => (
        <div className="card" key={c.id} style={{ marginBottom: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            <div><b>{c.title}</b> <span className="muted small">· {dt(c.created_at)} · {c.segment === "todos" ? "todos" : SEG[c.segment]}</span><br />
              <span className="small"><b>{c.sent}</b> de {c.total} enviadas{c.pending ? <> · <span style={{ color: "var(--warn)" }}>{c.pending} para enviar</span></> : null}{c.ignored ? ` · ${c.ignored} puladas` : ""}</span></div>
            <span style={{ display: "inline-flex", gap: 6 }}>
              <button type="button" className="btn ghost small" aria-expanded={open === c.id} onClick={() => setOpen(open === c.id ? null : c.id)}>{open === c.id ? "Fechar lista" : "Abrir lista de envio"}</button>
              {c.sent === 0 && <button type="button" className="btn ghost small danger" onClick={async () => { if (confirm("Apagar esta campanha e a lista de envio?") && await act(() => api(`/admin/whatsapp/campaigns/${c.id}`, { method: "DELETE" }), "Campanha apagada.")) reload(); }}>Apagar</button>}
            </span>
          </div>
          {open === c.id && <CampaignList id={c.id} onDone={reload} />}
        </div>))}
    </>
  );
}

function CampaignList({ id, onDone }: { id: number; onDone: () => void }) {
  const r = useFetch<Msgs>(`/admin/whatsapp/messages?kind=promocao&campaign_id=${id}&limit=200`);
  return <div style={{ marginTop: 12 }}>{!r.data ? <Loading error={r.error} loading={r.loading} /> : <MsgList items={r.data.items} onDone={() => { r.reload(); onDone(); }} empty="Ninguém na lista." />}</div>;
}

function Contatos({ reloadOv }: { reloadOv: () => void }) {
  const act = useAction();
  const [qIn, setQIn] = useState("");
  const [q, setQ] = useState("");
  const [f, setF] = useState({ name: "", phone: "", confirmed: false });
  useEffect(() => { const t = setTimeout(() => setQ(qIn.trim()), 300); return () => clearTimeout(t); }, [qIn]);
  const r = useFetch<Contacts>(`/admin/whatsapp/contacts${q ? `?q=${encodeURIComponent(q)}` : ""}`);
  const reload = () => { r.reload(); reloadOv(); };
  async function add(e: React.FormEvent) {
    e.preventDefault();
    if (await act(() => api("/admin/whatsapp/contacts", { json: f }), "Contato adicionado.")) { setF({ name: "", phone: "", confirmed: false }); reload(); }
  }
  return (
    <>
      <div className="grid g2" style={{ alignItems: "start" }}>
        <form className="card" onSubmit={add}>
          <h2 style={{ marginTop: 0 }}>Adicionar quem aceitou na loja</h2>
          <p className="muted small" style={{ marginTop: 0 }}>Para clientes do balcão que pediram para receber promoções. Quem compra pelo site e marca a opção entra sozinho.</p>
          <label htmlFor="cn">Nome</label>
          <input id="cn" value={f.name} maxLength={80} onChange={(e) => setF({ ...f, name: e.target.value })} required />
          <label htmlFor="cp">WhatsApp</label>
          <MaskedInput mask="phone" id="cp" value={f.phone} onValue={(v) => setF({ ...f, phone: v })} placeholder="(15) 99999-9999" required />
          <label style={{ display: "flex", gap: 8, alignItems: "flex-start", margin: "12px 0" }}><input type="checkbox" style={{ width: 18, height: 18, flex: "none", marginTop: 2 }} checked={f.confirmed} onChange={(e) => setF({ ...f, confirmed: e.target.checked })} /><span>O cliente me disse que aceita receber promoções por WhatsApp.</span></label>
          <button className="btn" type="submit">Adicionar</button>
        </form>
        <div className="card kpi"><span>Aceitaram receber promoções</span><b>{r.data?.opted_in ?? "…"}</b><small>Só essas pessoas entram nas campanhas. Guardamos quando e onde cada uma aceitou.</small></div>
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <label htmlFor="cq">Buscar por nome ou WhatsApp</label>
        <input id="cq" type="search" value={qIn} onChange={(e) => setQIn(e.target.value)} autoComplete="off" />
      </div>
      {!r.data ? <Loading error={r.error} loading={r.loading} /> : r.data.items.length === 0 ? <div className="card"><p className="empty">Nenhum contato ainda. Quem marcar &quot;Quero receber promoções&quot; ao comprar aparece aqui.</p></div> : (
        <div className="card flush" style={{ marginTop: 16 }}><div className="tablewrap"><table>
          <thead><tr><th>Cliente</th><th>Situação</th><th>Como entrou</th><th></th></tr></thead>
          <tbody>{r.data.items.map((c) => (
            <tr key={c.id}>
              <td><b>{c.name}</b><br /><span className="muted small">{phoneFmt(c.phone)}</span></td>
              <td>{c.opted_in ? <span className="pill ok">Aceitou</span> : <span className="pill">Saiu da lista</span>} {c.segment && <span className={SEG_PILL[c.segment]}>{SEG[c.segment]}</span>}</td>
              <td className="small">{SOURCE[c.source] ?? c.source}<br /><span className="muted">{c.opted_in && c.opted_in_at ? dt(c.opted_in_at) : c.opted_out_at ? `saiu ${dt(c.opted_out_at)}` : ""}</span></td>
              <td>{c.opted_in && <button type="button" className="btn ghost small" onClick={async () => { if (confirm(`Tirar ${c.name} da lista de promoções?`) && await act(() => api(`/admin/whatsapp/contacts/${c.id}/optout`, { method: "POST" }), "Cliente tirado da lista.")) reload(); }}>Tirar da lista</button>}</td>
            </tr>))}</tbody></table></div></div>
      )}
    </>
  );
}

export default function WhatsApp() {
  const ov = useFetch<Overview>("/admin/whatsapp");
  const [tab, setTab] = useState("compras");
  useEffect(() => { const h = window.location.hash.replace("#", ""); if (TABS.some(([k]) => k === h)) setTab(h); }, []);
  if (!ov.data) return <Loading error={ov.error} loading={ov.loading} />;
  const o = ov.data;
  return (
    <>
      <Head title="WhatsApp" sub="Mensagem de compra, promoções e quem aceitou receber. Tudo em português e sem custo de ferramenta." />
      <div className="grid g2" style={{ marginBottom: 16 }}>
        <div className="card kpi"><span>Número de acompanhamento</span><b style={{ fontSize: "1.1rem" }}>{o.mode === "meta" ? "Envio automático" : "Envio manual"}</b><small>Manda uma única mensagem por compra: agradecimento e link do pedido.</small></div>
        <div className="card kpi"><span>Número de atendimento e promoções</span><b style={{ fontSize: "1.1rem" }}>{o.support_phone_pretty || "Não preenchido"}</b><small>O WhatsApp da loja: atende dúvidas e envia as promoções. É o mesmo número para cortar custo.</small></div>
      </div>
      <div className="tabs" role="tablist">
        {TABS.map(([k, l]) => (
          <a key={k} href={`#${k}`} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{l}{k === "compras" && o.pending_purchase > 0 && <span className="n">{o.pending_purchase}</span>}{k === "promocoes" && o.pending_promo > 0 && <span className="n">{o.pending_promo}</span>}</a>))}
      </div>
      {tab === "compras" && <Compras ov={o} reloadOv={ov.reload} />}
      {tab === "promocoes" && <Promocoes ov={o} reloadOv={ov.reload} />}
      {tab === "contatos" && <Contatos reloadOv={ov.reload} />}
    </>
  );
}
