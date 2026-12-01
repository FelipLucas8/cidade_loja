"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { moneyField, parseMoney, phoneFmt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { PIX_HINTS, PIX_KINDS, pixMask } from "@/lib/masks";
import type { AdminProfile } from "@/lib/types";
import { MaskedInput } from "@/components/MaskedInput";
import { Head, Loading } from "@/components/admin/ui";
import { useAction, useToast } from "@/components/admin/Toast";
import { HeroSettings } from "@/components/admin/HeroSettings";
import { FaqSettings } from "@/components/admin/FaqSettings";

type F = Record<string, string> & { pickup_enabled: string; delivery_city_only: string; notice_enabled: string };
const b = (v: boolean) => (v ? "1" : "");

export default function Config() {
  const p = useFetch<AdminProfile>("/admin/profile");
  const act = useAction();
  const toast = useToast();
  const [f, setF] = useState<F | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const d = p.data;
    if (!d) return;
    const wa = d.whatsapp.replace(/^55(?=\d{10,11}$)/, "");
    setF({
      store_name: d.store_name, city: d.city, whatsapp: phoneFmt(wa), instagram: d.instagram, public_url: d.public_url, accent: d.accent,
      banner_title: d.banner_title, banner_text: d.banner_text, about: d.about, hours: d.hours, delivery_eta: d.delivery_eta, policy: d.policy,
      delivery_fee: moneyField(d.delivery_fee_cents, true), pickup_enabled: b(d.pickup_enabled), pickup_address: d.pickup_address, delivery_city_only: b(d.delivery_city_only),
      notice_enabled: b(d.notice_enabled), notice_text: d.notice_text,
      reserve_hours: String(d.reserve_hours), low_stock_default: String(d.low_stock_default), pix_key: d.pix_key, pix_key_type: d.pix_key_type || "cpf", pix_name: d.pix_name,
      seller_name: d.seller.name, seller_doc: d.seller.doc_formatted, seller_address: d.seller.address, seller_email: d.seller.email,
    });
  }, [p.data]);
  if (!p.data || !f) return <Loading error={p.error} loading={p.loading} />;
  const set = (k: string) => (v: string) => setF((o) => (o ? { ...o, [k]: v } : o));
  const inp = (k: string) => ({ value: f[k], onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => set(k)(e.target.value) });

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    const ok = await act(async () => {
      const r = await api<{ notes?: string[] }>("/admin/profile", { method: "PUT", json: {
        store_name: f!.store_name, city: f!.city, whatsapp: f!.whatsapp, instagram: f!.instagram, public_url: f!.public_url, accent: f!.accent,
        banner_title: f!.banner_title, banner_text: f!.banner_text, about: f!.about, hours: f!.hours, delivery_eta: f!.delivery_eta, policy: f!.policy,
        delivery_fee_cents: parseMoney(f!.delivery_fee), pickup_enabled: !!f!.pickup_enabled, pickup_address: f!.pickup_address, delivery_city_only: !!f!.delivery_city_only,
        notice_enabled: !!f!.notice_enabled, notice_text: f!.notice_text,
        reserve_hours: Number(f!.reserve_hours) || 24, low_stock_default: Number(f!.low_stock_default) || 0,
        pix_key: f!.pix_key, pix_key_type: f!.pix_key_type, pix_name: f!.pix_name,
        seller_name: f!.seller_name, seller_doc: f!.seller_doc, seller_address: f!.seller_address, seller_email: f!.seller_email,
      } });
      r.notes?.forEach((n) => toast(n));
    }, "Configurações salvas.");
    setBusy(false);
    if (ok) p.reload();
  }
  const kind = f.pix_key_type;
  return (
    <>
      <Head title="Configurações" sub="Dados da loja, do Pix, da entrega e de quem vende." />
      <HeroSettings />
      <form onSubmit={save}>
        <div className="card">
          <h2>A loja</h2>
          <div className="row">
            <div><label htmlFor="sn">Nome da loja</label><input id="sn" required maxLength={60} {...inp("store_name")} /></div>
            <div><label htmlFor="ct">Cidade</label><MaskedInput mask="city" id="ct" value={f.city} onValue={set("city")} /></div>
            <div><label htmlFor="ac">Cor da marca</label><input id="ac" type="color" style={{ height: 40, padding: 3 }} {...inp("accent")} /></div>
          </div>
          <div className="row">
            <div><label htmlFor="wa">WhatsApp de atendimento e promoções</label><MaskedInput mask="phone" id="wa" value={f.whatsapp} onValue={set("whatsapp")} placeholder="(15) 99999-9999" /></div>
            <div><label htmlFor="ig">Instagram (sem @)</label><MaskedInput mask="handle" id="ig" value={f.instagram} onValue={set("instagram")} /></div>
            <div><label htmlFor="url">Endereço da loja na internet</label><MaskedInput mask="url" id="url" value={f.public_url} onValue={set("public_url")} placeholder="https://..." /></div>
          </div>
          <p className="muted small" style={{ margin: "10px 0 0" }}>O WhatsApp acima é o número que atende os clientes e envia as promoções. A mensagem automática de compra sai de outro número, o de acompanhamento (veja a aba WhatsApp).</p>
          <p className="muted small" style={{ margin: "14px 0 0" }}>O título e o texto da vitrine aparecem no topo quando ele está no modo &quot;Só texto&quot;. Eles também servem para o Google e para quem usa leitor de tela.</p>
          <label htmlFor="bt">Título da vitrine</label><input id="bt" maxLength={80} {...inp("banner_title")} />
          <label htmlFor="bx">Texto da vitrine</label><textarea id="bx" maxLength={300} {...inp("banner_text")} />
          <label htmlFor="ab">Sobre a loja (página &quot;Quem somos&quot;)</label><textarea id="ab" maxLength={1200} {...inp("about")} />
          <label htmlFor="hr">Horário de atendimento</label><input id="hr" maxLength={80} placeholder="seg a sáb, 9h às 18h" {...inp("hours")} />
        </div>

        <div className="card">
          <h2>Pix para receber pelo site</h2>
          <p className="muted small">O cliente vê o QR Code e o copia e cola com a sua chave. Você confere no banco e confirma o pagamento no painel.</p>
          <div className="row">
            <div><label htmlFor="pk">Tipo de chave</label><select id="pk" value={kind} onChange={(e) => { set("pix_key_type")(e.target.value); set("pix_key")(""); }}>{Object.entries(PIX_KINDS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
            <div style={{ flex: 2 }}><label htmlFor="pkk">Chave Pix</label><MaskedInput mask={pixMask(kind)} id="pkk" value={f.pix_key} onValue={set("pix_key")} placeholder={PIX_HINTS[kind]} /></div>
            <div><label htmlFor="pn">Nome que aparece no Pix</label><MaskedInput mask="pixname" id="pn" value={f.pix_name} onValue={set("pix_name")} /></div>
          </div>
        </div>

        <div className="card">
          <h2>Aviso ao entrar na loja</h2>
          <p className="muted small" style={{ marginTop: 0 }}>Uma janela pequena e discreta que aparece uma vez por semana para cada visitante, só na vitrine e nas páginas de produto. Bom para avisar do prazo de entrega.</p>
          <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" style={{ width: "auto" }} checked={!!f.notice_enabled} onChange={(e) => set("notice_enabled")(b(e.target.checked))} />Mostrar o aviso</label>
          <label htmlFor="nt">Texto do aviso</label><input id="nt" maxLength={160} placeholder="Compras feitas para Alumínio-SP chegam em menos de 24 horas." {...inp("notice_text")} />
          <p className="muted small" style={{ marginBottom: 0 }}>Só prometa o que você consegue cumprir: o texto vale como oferta para o cliente. Para mudar o texto e o aviso voltar a aparecer para quem já viu, basta salvar um texto novo.</p>
        </div>
        <div className="card">
          <h2>Entrega e reserva</h2>
          <div className="row">
            <div><label htmlFor="fee">Valor da entrega (R$)</label><MaskedInput mask="money" id="fee" value={f.delivery_fee} onValue={set("delivery_fee")} placeholder="grátis" /></div>
            <div><label htmlFor="rh">Horas de reserva sem pagar</label><MaskedInput mask="int" id="rh" value={f.reserve_hours} onValue={set("reserve_hours")} /></div>
            <div><label htmlFor="ls">Avisar estoque baixo a partir de</label><MaskedInput mask="int" id="ls" value={f.low_stock_default} onValue={set("low_stock_default")} /></div>
          </div>
          <label htmlFor="eta">Texto do prazo de entrega</label><input id="eta" maxLength={120} placeholder="Entregamos em até 2 dias úteis." {...inp("delivery_eta")} />
          <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" style={{ width: "auto" }} checked={!!f.delivery_city_only} onChange={(e) => set("delivery_city_only")(b(e.target.checked))} />Entregar só na minha cidade</label>
          <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" style={{ width: "auto" }} checked={!!f.pickup_enabled} onChange={(e) => set("pickup_enabled")(b(e.target.checked))} />Permitir retirada na loja</label>
          {f.pickup_enabled && <><label htmlFor="pa">Endereço para retirada</label><input id="pa" maxLength={160} {...inp("pickup_address")} /></>}
          <label htmlFor="po">Outras regras de troca e entrega (aparece na página de entrega)</label><textarea id="po" maxLength={1200} {...inp("policy")} />
        </div>

        <div className="card">
          <h2>Quem vende</h2>
          <p className="muted small">A lei do comércio eletrônico exige mostrar quem vende. Aparece no rodapé e nas páginas de política da loja.</p>
          <div className="row">
            <div><label htmlFor="sl">Nome ou razão social</label><MaskedInput mask="person" id="sl" value={f.seller_name} onValue={set("seller_name")} /></div>
            <div><label htmlFor="sd">CPF ou CNPJ</label><MaskedInput mask="cpfcnpj" id="sd" value={f.seller_doc} onValue={set("seller_doc")} /></div>
          </div>
          <label htmlFor="sa">Endereço</label><input id="sa" maxLength={160} {...inp("seller_address")} />
          <label htmlFor="se">E-mail de contato</label><MaskedInput mask="email" id="se" value={f.seller_email} onValue={set("seller_email")} />
        </div>
        <p><button className={`btn${busy ? " is-busy" : ""}`} type="submit">Salvar configurações</button></p>
      </form>
      <FaqSettings />
    </>
  );
}
