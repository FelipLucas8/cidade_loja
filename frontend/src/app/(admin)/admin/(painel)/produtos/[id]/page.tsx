"use client";
import { use, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { brl, dt, moneyField, parseMoney } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { DiscountField, DiscountHint } from "@/components/admin/DiscountField";
import { MaskedInput } from "@/components/MaskedInput";
import { FilePick, Head, Loading } from "@/components/admin/ui";
import { useAction, useToast } from "@/components/admin/Toast";
import type { AdminProduct } from "../page";

interface Variant {
  id: number; sku: string; option1: string; option2: string; label: string; barcode: string; active: boolean; price_cents: number; price_override: boolean;
  store: { on_hand: number; reserved: number }; online: { on_hand: number; reserved: number }; total: number;
}
interface Full extends AdminProduct {
  supplier: string; description: string; low_stock_threshold: number | null; photos: { id: number; url: string; original: string }[]; variants: Variant[];
}
interface Move { id: number; at: string; delta: number; reason: string; channel: string; note: string; label: string }
const REASONS: Record<string, string> = { initial: "Estoque inicial", purchase: "Compra", adjustment: "Ajuste", count: "Contagem", sale: "Venda", return: "Devolução", reallocation: "Remanejamento", transfer_in: "Entrada", transfer_out: "Saída", damage: "Perda" };

type Panel = { kind: "receive" | "adjust" | "move"; v: Variant } | null;

export default function Produto({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const p = useFetch<Full>(`/admin/products/${id}`);
  const mv = useFetch<{ items: Move[] }>(`/admin/stock/movements?product_id=${id}&limit=30`);
  const types = useFetch<{ items: { id: number; name: string; label1: string; label2: string }[] }>("/admin/product-types");
  const act = useAction();
  const toast = useToast();
  const [f, setF] = useState<{ name: string; type_id: number; category: string; brand: string; supplier: string; description: string; price: string; compare: string; cost: string; threshold: string; published_online: boolean; active: boolean } | null>(null);
  const [panel, setPanel] = useState<Panel>(null);
  const [nv, setNv] = useState({ option1: "", option2: "", qty: "" });
  const [upBusy, setUpBusy] = useState(false);

  useEffect(() => {
    const d = p.data;
    if (d) setF({ name: d.name, type_id: d.type?.id ?? 0, category: d.category, brand: d.brand, supplier: d.supplier, description: d.description, price: moneyField(d.price_cents), compare: moneyField(d.compare_at_cents, true), cost: moneyField(d.cost_cents, true), threshold: d.low_stock_threshold == null ? "" : String(d.low_stock_threshold), published_online: d.published_online, active: d.active });
  }, [p.data]);

  const refresh = () => { p.reload(); mv.reload(); };
  if (!p.data || !f) return <Loading error={p.error} loading={p.loading} />;
  const d = p.data;
  const label1 = d.type?.label1 || "Tamanho";

  async function save(e: React.FormEvent) {
    e.preventDefault();
    const ok = await act(() => api(`/admin/products/${id}`, { method: "PATCH", json: {
      name: f!.name, type_id: f!.type_id, category: f!.category, brand: f!.brand, supplier: f!.supplier, description: f!.description,
      price_cents: parseMoney(f!.price), ...(parseMoney(f!.compare) ? { compare_at_cents: parseMoney(f!.compare) } : { clear_compare_at: true }), cost_cents: parseMoney(f!.cost), published_online: f!.published_online, active: f!.active,
      ...(f!.threshold === "" ? { clear_threshold: true } : { low_stock_threshold: Number(f!.threshold) }),
    } }), "Produto salvo.");
    if (ok) refresh();
  }
  async function upload(files: File[]) {
    setUpBusy(true);
    for (const file of files) {
      const fd = new FormData(); fd.append("file", file);
      if (!(await act(() => api(`/admin/products/${id}/photos`, { form: fd })))) break;
    }
    setUpBusy(false); toast("Fotos enviadas."); refresh();
  }
  async function copyCaption() {
    try { const c = await api<{ text: string }>(`/admin/products/${id}/caption`); await navigator.clipboard.writeText(c.text); toast("Legenda copiada. Cole no Instagram ou no WhatsApp."); } catch (e) { toast((e as Error).message, true); }
  }
  async function addVariant(e: React.FormEvent) {
    e.preventDefault();
    if (await act(() => api(`/admin/products/${id}/variants`, { json: { option1: nv.option1, option2: nv.option2, qty: Number(nv.qty) || 0 } }), "Opção adicionada.")) { setNv({ option1: "", option2: "", qty: "" }); refresh(); }
  }

  return (
    <>
      <Head title={d.name} sub={`${d.code}${d.category ? ` · ${d.category}` : ""} · ${d.stock.total} peça(s) no total`}>
        <button className="btn ghost" onClick={copyCaption}>Copiar legenda</button>
        {d.active && d.published_online && <a className="btn ghost" href={`/p/${d.id}`} target="_blank" rel="noopener">Ver na loja</a>}
      </Head>

      <div className="card">
        <h2>Fotos</h2>
        <div className="photos-row" style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 12 }}>
          {d.photos.map((ph, i) => (
            <figure key={ph.id} style={{ margin: 0, width: 120 }}>
              <img src={ph.url} alt={`Foto ${i + 1}`} style={{ width: 120, height: 150, objectFit: "cover", borderRadius: 8, display: "block" }} />
              <div style={{ display: "flex", gap: 6, marginTop: 6, flexWrap: "wrap" }}>
                {i === 0 ? <span className="pill ok">principal</span> : <button className="btn ghost small" onClick={async () => { if (await act(() => api(`/admin/photos/${ph.id}/main`, { method: "POST" }))) refresh(); }}>Tornar principal</button>}
                <button className="btn ghost small danger" onClick={async () => { if (confirm("Apagar esta foto?") && (await act(() => api(`/admin/photos/${ph.id}`, { method: "DELETE" })))) refresh(); }}>Apagar</button>
              </div>
            </figure>
          ))}
          {!d.photos.length && <p className="empty">Sem foto ainda. Foto de celular com boa luz já serve.</p>}
        </div>
        <FilePick label="Enviar fotos" onFiles={upload} busy={upBusy} />
      </div>

      <div className="card">
        <h2>Opções e estoque</h2>
        <div className="tablewrap"><table>
          <thead><tr><th>{label1}{d.type?.label2 ? ` / ${d.type.label2}` : ""}</th><th>Código</th><th className="n">Balcão</th><th className="n">Online</th><th className="n">Reservado</th><th>Ações</th></tr></thead>
          <tbody>
            {d.variants.map((v) => (
              <tr key={v.id} style={v.active ? undefined : { opacity: 0.55 }}>
                <td><b>{v.label}</b>{v.price_override && <span className="muted small"> · {brl(v.price_cents)}</span>}{!v.active && <span className="pill" style={{ marginLeft: 6 }}>inativa</span>}</td>
                <td className="muted small">{v.sku}</td>
                <td className="n">{v.store.on_hand}</td><td className="n">{v.online.on_hand}</td><td className="n">{v.store.reserved + v.online.reserved}</td>
                <td style={{ whiteSpace: "nowrap" }}>
                  <button className="btn ghost small" onClick={() => setPanel({ kind: "receive", v })}>Entrada</button>{" "}
                  <button className="btn ghost small" onClick={() => setPanel({ kind: "adjust", v })}>Ajustar</button>{" "}
                  <button className="btn ghost small" onClick={() => setPanel({ kind: "move", v })}>Mover entre canais</button>{" "}
                  <button className="btn ghost small" onClick={async () => { if (await act(() => api(`/admin/variants/${v.id}`, { method: "PATCH", json: { active: !v.active } }))) refresh(); }}>{v.active ? "Desativar" : "Ativar"}</button>
                </td>
              </tr>
            ))}
          </tbody></table></div>
        {panel && <StockPanel panel={panel} onClose={() => setPanel(null)} onDone={() => { setPanel(null); refresh(); }} />}
        <form onSubmit={addVariant} className="row" style={{ alignItems: "end", marginTop: 14 }}>
          <div><label>Nova opção ({label1.toLowerCase()})</label><input required={!nv.option2} value={nv.option1} onChange={(e) => setNv({ ...nv, option1: e.target.value })} /></div>
          {d.type?.label2 ? <div><label>{d.type.label2}</label><input value={nv.option2} onChange={(e) => setNv({ ...nv, option2: e.target.value })} /></div> : null}
          <div><label>Quantidade</label><MaskedInput mask="int" value={nv.qty} onValue={(v) => setNv({ ...nv, qty: v })} placeholder="0" /></div>
          <button className="btn ghost" type="submit">Adicionar opção</button>
        </form>
      </div>

      <form className="card" onSubmit={save}>
        <h2>Dados do produto</h2>
        <div className="row">
          <div style={{ flex: 2 }}><label htmlFor="name">Nome</label><input id="name" required minLength={2} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></div>
          <div><label htmlFor="type">Tipo</label><select id="type" value={f.type_id} onChange={(e) => setF({ ...f, type_id: Number(e.target.value) })}>{types.data?.items.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></div>
        </div>
        <div className="row">
          <div><label>Categoria</label><input value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })} /></div>
          <div><label>Marca</label><input value={f.brand} onChange={(e) => setF({ ...f, brand: e.target.value })} /></div>
          <div><label>Fornecedor</label><input value={f.supplier} onChange={(e) => setF({ ...f, supplier: e.target.value })} /></div>
        </div>
        <div className="row">
          <div><label>Preço de venda (R$)</label><MaskedInput mask="money" required value={f.price} onValue={(v) => setF({ ...f, price: v })} /></div>
          <DiscountField value={f.compare} onValue={(v) => setF({ ...f, compare: v })} />
          <div><label>Custo (R$)</label><MaskedInput mask="money" value={f.cost} onValue={(v) => setF({ ...f, cost: v })} /></div>
          <div><label>Avisar quando restar (peças)</label><MaskedInput mask="int" value={f.threshold} onValue={(v) => setF({ ...f, threshold: v })} placeholder="padrão da loja" /></div>
        </div>
        <DiscountHint price={f.price} value={f.compare} />
        <label>Descrição</label><textarea value={f.description} maxLength={3000} onChange={(e) => setF({ ...f, description: e.target.value })} />
        <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" style={{ width: "auto" }} checked={f.published_online} onChange={(e) => setF({ ...f, published_online: e.target.checked })} />Mostrar na loja online</label>
        <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" style={{ width: "auto" }} checked={f.active} onChange={(e) => setF({ ...f, active: e.target.checked })} />Produto ativo</label>
        <p><button className="btn" type="submit">Salvar</button></p>
      </form>

      <div className="card flush"><h2>Histórico de movimentos <a className="small" style={{ fontWeight: 400, textDecoration: "underline", marginLeft: 8 }} href={`/admin/relatorios?product_id=${id}`}>Ver relatório completo</a></h2>
        {mv.data?.items.length ? <div className="tablewrap"><table><thead><tr><th>Quando</th><th>Opção</th><th>Motivo</th><th>Canal</th><th className="n">Qtd</th></tr></thead><tbody>
          {mv.data.items.map((m) => <tr key={m.id}><td className="muted small">{dt(m.at)}</td><td>{m.label}</td><td>{REASONS[m.reason] ?? m.reason}{m.note ? <span className="muted small"> · {m.note}</span> : null}</td><td>{m.channel === "store" ? "Balcão" : "Online"}</td><td className="n"><b>{m.delta > 0 ? "+" : ""}{m.delta}</b></td></tr>)}
        </tbody></table></div> : <p className="empty" style={{ padding: "6px 18px 16px" }}>Nenhum movimento ainda.</p>}
      </div>
    </>
  );
}

function StockPanel({ panel, onClose, onDone }: { panel: NonNullable<Panel>; onClose: () => void; onDone: () => void }) {
  const act = useAction();
  const { kind, v } = panel;
  const [qty, setQty] = useState("");
  const [cost, setCost] = useState("");
  const [note, setNote] = useState("");
  const [channel, setChannel] = useState<"store" | "online">("store");
  const [dir, setDir] = useState<"in" | "out">("in");
  const [reason, setReason] = useState("adjustment");
  const [from, setFrom] = useState<"store" | "online">("store");
  const n = Number(qty) || 0;
  async function go(e: React.FormEvent) {
    e.preventDefault();
    if (n <= 0) return;
    const run = kind === "receive"
      ? () => api("/admin/stock/receive", { json: { variant_id: v.id, qty: n, unit_cost_cents: cost ? parseMoney(cost) : null, note } })
      : kind === "adjust"
        ? () => api("/admin/stock/adjust", { json: { variant_id: v.id, channel, delta: dir === "in" ? n : -n, reason, note } })
        : () => api("/admin/stock/reallocate", { json: { variant_id: v.id, from_channel: from, to_channel: from === "store" ? "online" : "store", qty: n } });
    if (await act(run, "Estoque atualizado.")) onDone();
  }
  const title = kind === "receive" ? `Entrada de mercadoria: ${v.label}` : kind === "adjust" ? `Ajustar estoque: ${v.label}` : `Mover entre canais: ${v.label}`;
  return (
    <form onSubmit={go} className="card" style={{ background: "#faf9f6", marginTop: 14 }}>
      <h3>{title}</h3>
      <div className="row" style={{ alignItems: "end" }}>
        {kind === "adjust" && <>
          <div><label>Onde</label><select value={channel} onChange={(e) => setChannel(e.target.value as "store" | "online")}><option value="store">Balcão ({v.store.on_hand})</option><option value="online">Loja online ({v.online.on_hand})</option></select></div>
          <div><label>O que houve</label><select value={dir} onChange={(e) => setDir(e.target.value as "in" | "out")}><option value="in">Sobrou peça (+)</option><option value="out">Faltou peça (−)</option></select></div>
          <div><label>Motivo</label><select value={reason} onChange={(e) => setReason(e.target.value)}><option value="adjustment">Ajuste</option><option value="count">Contagem</option><option value="damage">Perda ou defeito</option></select></div>
        </>}
        {kind === "move" && <div><label>Tirar de</label><select value={from} onChange={(e) => setFrom(e.target.value as "store" | "online")}><option value="store">Balcão ({v.store.on_hand}) e levar para a loja online</option><option value="online">Loja online ({v.online.on_hand}) e levar para o balcão</option></select></div>}
        <div><label>Quantidade</label><MaskedInput mask="int" autoFocus value={qty} onValue={setQty} /></div>
        {kind === "receive" && <div><label>Custo de cada peça (R$)</label><MaskedInput mask="money" value={cost} onValue={setCost} placeholder="opcional" /></div>}
        {kind !== "move" && <div style={{ flex: 2 }}><label>Observação</label><input maxLength={200} value={note} onChange={(e) => setNote(e.target.value)} /></div>}
      </div>
      <p style={{ marginBottom: 0 }}><button className="btn" type="submit">Confirmar</button> <button className="btn ghost" type="button" onClick={onClose}>Cancelar</button></p>
    </form>
  );
}
