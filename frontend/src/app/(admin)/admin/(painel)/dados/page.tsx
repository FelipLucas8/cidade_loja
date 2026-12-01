"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { phoneFmt } from "@/lib/format";
import { useFetch } from "@/lib/hooks";
import { PIX_HINTS, PIX_KINDS, pixMask } from "@/lib/masks";
import type { AdminProfile } from "@/lib/types";
import { MaskedInput } from "@/components/MaskedInput";
import { Head, Loading } from "@/components/admin/ui";
import { useAction, useToast } from "@/components/admin/Toast";

export default function Dados() {
  const p = useFetch<AdminProfile>("/admin/profile");
  const act = useAction();
  const toast = useToast();
  const [f, setF] = useState<Record<string, string> | null>(null);
  const [busy, setBusy] = useState(false);
  const [pw, setPw] = useState({ current: "", next: "" });

  useEffect(() => {
    const d = p.data;
    if (!d) return;
    setF({
      store_name: d.store_name, city: d.city, whatsapp: phoneFmt(d.whatsapp.replace(/^55(?=\d{10,11}$)/, "")), hours: d.hours,
      seller_name: d.seller.name, seller_doc: d.seller.doc_formatted, seller_address: d.seller.address, seller_email: d.seller.email,
      pix_key: d.pix_key, pix_key_type: d.pix_key_type || "cpf", pix_name: d.pix_name,
    });
  }, [p.data]);
  if (!p.data || !f) return <Loading error={p.error} loading={p.loading} />;
  const set = (k: string) => (v: string) => setF((o) => (o ? { ...o, [k]: v } : o));
  const inp = (k: string) => ({ value: f[k], onChange: (e: React.ChangeEvent<HTMLInputElement>) => set(k)(e.target.value) });

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    const ok = await act(async () => {
      const r = await api<{ notes?: string[] }>("/admin/profile", { method: "PUT", json: {
        store_name: f!.store_name, city: f!.city, whatsapp: f!.whatsapp, hours: f!.hours, seller_name: f!.seller_name, seller_doc: f!.seller_doc,
        seller_address: f!.seller_address, seller_email: f!.seller_email, pix_key: f!.pix_key, pix_key_type: f!.pix_key_type, pix_name: f!.pix_name,
      } });
      r.notes?.forEach((n) => toast(n));
    }, "Dados salvos.");
    setBusy(false);
    if (ok) p.reload();
  }
  async function changePassword(e: React.FormEvent) {
    e.preventDefault();
    if (await act(() => api("/auth/password", { method: "PUT", json: { current: pw.current, new: pw.next } }), "Senha trocada.")) setPw({ current: "", next: "" });
  }
  const kind = f.pix_key_type;
  return (
    <>
      <Head title="Dados da loja" sub="Usados pela Cidade Loja para retirar as peças, conferir as notas fiscais e fazer o repasse." />
      <form onSubmit={save}>
        <div className="card">
          <h2>A loja</h2>
          <div className="row">
            <div><label htmlFor="sn">Nome da loja</label><input id="sn" required maxLength={60} {...inp("store_name")} /></div>
            <div><label htmlFor="ct">Cidade</label><MaskedInput mask="city" id="ct" value={f.city} onValue={set("city")} /></div>
            <div><label htmlFor="wa">WhatsApp da loja</label><MaskedInput mask="phone" id="wa" value={f.whatsapp} onValue={set("whatsapp")} placeholder="(15) 99999-9999" /></div>
          </div>
          <label htmlFor="sa">Endereço da loja (onde a Cidade Loja retira as peças)</label><input id="sa" maxLength={160} {...inp("seller_address")} />
          <label htmlFor="hr">Horário de funcionamento</label><input id="hr" maxLength={80} placeholder="seg a sáb, 9h às 18h" {...inp("hours")} />
        </div>
        <div className="card">
          <h2>Empresa e nota fiscal</h2>
          <p className="muted small" style={{ marginTop: 0 }}>A nota fiscal ao cliente é emitida por você, com o CNPJ da sua loja. Com o CNPJ aqui, o sistema confere se a chave da nota é mesmo da sua loja.</p>
          <div className="row">
            <div><label htmlFor="sl">Razão social</label><MaskedInput mask="person" id="sl" value={f.seller_name} onValue={set("seller_name")} /></div>
            <div><label htmlFor="sd">CNPJ</label><MaskedInput mask="cpfcnpj" id="sd" value={f.seller_doc} onValue={set("seller_doc")} /></div>
            <div><label htmlFor="se">E-mail de contato</label><MaskedInput mask="email" id="se" value={f.seller_email} onValue={set("seller_email")} /></div>
          </div>
        </div>
        <div className="card">
          <h2>Pix para receber os repasses</h2>
          <div className="row">
            <div><label htmlFor="pk">Tipo de chave</label><select id="pk" value={kind} onChange={(e) => { set("pix_key_type")(e.target.value); set("pix_key")(""); }}>{Object.entries(PIX_KINDS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
            <div style={{ flex: 2 }}><label htmlFor="pkk">Chave Pix</label><MaskedInput mask={pixMask(kind)} id="pkk" value={f.pix_key} onValue={set("pix_key")} placeholder={PIX_HINTS[kind]} /></div>
            <div><label htmlFor="pn">Nome do titular</label><MaskedInput mask="pixname" id="pn" value={f.pix_name} onValue={set("pix_name")} /></div>
          </div>
        </div>
        <p><button className={`btn${busy ? " is-busy" : ""}`} type="submit">Salvar dados</button></p>
      </form>
      <form className="card" onSubmit={changePassword}>
        <h2>Trocar minha senha</h2>
        <div className="row">
          <div><label htmlFor="pc">Senha atual</label><input id="pc" type="password" autoComplete="current-password" required value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} /></div>
          <div><label htmlFor="pn2">Senha nova (mínimo 8 caracteres)</label><input id="pn2" type="password" autoComplete="new-password" required minLength={8} value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} /></div>
        </div>
        <p style={{ marginBottom: 0 }}><button className="btn ghost" type="submit">Trocar senha</button></p>
      </form>
    </>
  );
}
