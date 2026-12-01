"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { cart, useCart } from "@/lib/cart";
import { brl } from "@/lib/format";
import type { CartCheck, Store } from "@/lib/types";
import { Steps } from "@/components/Steps";
import { MaskedInput } from "@/components/MaskedInput";

const norm = (t: string) => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

export default function Finalizar() {
  const router = useRouter();
  const items = useCart();
  const [store, setStore] = useState<Store | null>(null);
  const [data, setData] = useState<CartCheck | null>(null);
  const [loadErr, setLoadErr] = useState("");
  const [f, setF] = useState({ name: "", phone: "", delivery: "entrega" as "entrega" | "retirada", cep: "", number: "", street: "", neighborhood: "", complement: "", marketing_opt_in: false });
  const [cepMsg, setCepMsg] = useState<{ t: string; c: string }>({ t: "", c: "" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const auto = useRef({ street: false, nb: false });
  const last = useRef("");
  const seq = useRef(0);
  const numRef = useRef<HTMLInputElement>(null);
  const set = (k: Exclude<keyof typeof f, "marketing_opt_in">) => (v: string) => setF((o) => ({ ...o, [k]: v }));
  const key = JSON.stringify(items);

  useEffect(() => { api<Store>("/public/store").then(setStore).catch((e) => setLoadErr(e.message)); }, []);
  useEffect(() => {
    if (!items.length) { setData({ lines: [], subtotal_cents: 0, ok: false }); return; }
    api<CartCheck>("/public/cart/check", { json: { lines: items } }).then(setData).catch((e) => setLoadErr(e.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  function lookCep(v: string) {
    const d = v.replace(/\D/g, "");
    if (d.length !== 8) { last.current = ""; setCepMsg({ t: "", c: "" }); return; }
    if (d === last.current) return;
    last.current = d;
    const my = ++seq.current;
    setCepMsg({ t: "Buscando endereço…", c: "busy" });
    api<{ state: string; street?: string; neighborhood?: string; city?: string; uf?: string }>(`/public/cep/${d}`)
      .then((j) => {
        if (my !== seq.current || !store) return;
        if (j.state === "ok") {
          setF((o) => ({
            ...o,
            street: j.street && (!o.street || auto.current.street) ? j.street : o.street,
            neighborhood: j.neighborhood && (!o.neighborhood || auto.current.nb) ? j.neighborhood : o.neighborhood,
          }));
          if (j.street) auto.current.street = true;
          if (j.neighborhood) auto.current.nb = true;
          const where = `${j.city ?? ""}${j.uf ? " / " + j.uf : ""}`;
          if (store.delivery_city_only && store.city && norm(j.city ?? "") !== norm(store.city)) setCepMsg({ t: `Por enquanto entregamos só em ${store.city}. Esse CEP é de ${where}.`, c: "bad" });
          else { setCepMsg({ t: `✓ ${where}`, c: "ok" }); numRef.current?.focus(); }
        } else if (j.state === "notfound") setCepMsg({ t: "Não encontramos esse CEP. Confira os números.", c: "bad" });
        else setCepMsg({ t: "Não deu para conferir o CEP agora. Preencha o endereço com atenção.", c: "warn" });
      })
      .catch(() => my === seq.current && setCepMsg({ t: "Não deu para conferir o CEP agora. Preencha o endereço com atenção.", c: "warn" }));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    setErr(""); setBusy(true);
    try {
      const r = await api<{ token: string }>("/public/checkout", { json: { lines: items, customer: f } });
      cart.clear();
      router.push(`/pedido/${r.token}`);
    } catch (ex) {
      setErr((ex as Error).message);
      setBusy(false);
    }
  }

  if (loadErr) return <div className="w"><h1 className="ptitle">Finalizar pedido</h1><div className="empty">{loadErr}</div></div>;
  if (!store || !data) return <div className="w"><h1 className="ptitle">Finalizar pedido</h1><Steps at={2} /><div className="empty">Carregando…</div></div>;
  if (!data.lines.length) return <div className="w narrow"><h1 className="ptitle">Finalizar pedido</h1><div className="empty">Sua sacola está vazia.<br /><br /><a className="btn" href="/">Ver produtos</a></div></div>;

  const pickup = f.delivery === "retirada";
  const fee = pickup ? 0 : store.delivery_fee_cents;
  const lines = data.lines.filter((l) => l.ok);
  return (
    <div className="w">
      <h1 className="ptitle">Finalizar pedido</h1>
      <Steps at={2} />
      {!data.ok && <p className="notice bad" role="alert">Alguns itens da sacola mudaram. <a href="/sacola" style={{ textDecoration: "underline" }}>Revise a sacola</a> antes de continuar.</p>}
      <form className="checkout" onSubmit={submit}>
        <div>
          <fieldset>
            <legend>Seus dados</legend>
            <label htmlFor="name">Nome completo</label>
            <MaskedInput mask="person" id="name" name="name" value={f.name} onValue={set("name")} required maxLength={80} autoComplete="name" placeholder="Maria da Silva" />
            <label htmlFor="phone">WhatsApp</label>
            <MaskedInput mask="phone" id="phone" name="phone" value={f.phone} onValue={set("phone")} required placeholder="(15) 99999-9999" autoComplete="tel-national" />
            <p className="hint" style={{ textAlign: "left" }}>Logo depois da compra enviamos uma mensagem de agradecimento com o link para acompanhar o pedido. É a única mensagem automática: toda atualização aparece nesse link.</p>
            <div className="optin">
              <input type="checkbox" id="optin" checked={f.marketing_opt_in} onChange={(e) => setF((o) => ({ ...o, marketing_opt_in: e.target.checked }))} />
              <label htmlFor="optin">Quero receber promoções e novidades da {store.store_name} no WhatsApp.<small>Opcional. Para sair, é só responder SAIR.</small></label>
            </div>
          </fieldset>
          <fieldset>
            <legend>Como receber</legend>
            {store.pickup_enabled ? (
              <div className="choice">
                <input type="radio" name="delivery" id="d1" checked={!pickup} onChange={() => set("delivery")("entrega")} />
                <label htmlFor="d1"><b>Entrega{store.city ? ` em ${store.city}` : ""}</b><span>{store.delivery_fee_cents ? brl(store.delivery_fee_cents) : "Sem custo"}</span></label>
                <input type="radio" name="delivery" id="d2" checked={pickup} onChange={() => set("delivery")("retirada")} />
                <label htmlFor="d2"><b>Retirar na loja</b><span>Sem custo{store.pickup_address ? ` · ${store.pickup_address}` : ""}</span></label>
              </div>
            ) : (
              <p className="shipnote"><b>Entrega{store.city ? ` em ${store.city}` : ""}</b> · {store.delivery_fee_cents ? brl(store.delivery_fee_cents) : "Sem custo"}</p>
            )}
            {!pickup && (
              <div id="addr">
                <div className="two">
                  <div>
                    <label htmlFor="cep">CEP</label>
                    <MaskedInput mask="cep" id="cep" name="cep" value={f.cep} onValue={(v) => { set("cep")(v); lookCep(v); }} placeholder="18000-000" autoComplete="postal-code" />
                    <p className={`cepmsg ${cepMsg.c}`} role="status" aria-live="polite">{cepMsg.t}</p>
                  </div>
                  <div>
                    <label htmlFor="number">Número</label>
                    <MaskedInput mask="housenum" ref={numRef} id="number" name="number" value={f.number} onValue={set("number")} maxLength={10} placeholder="120 ou S/N" />
                  </div>
                </div>
                <label htmlFor="street">Rua</label>
                <input id="street" name="street" value={f.street} onChange={(e) => { auto.current.street = false; set("street")(e.target.value); }} maxLength={100} autoComplete="address-line1" placeholder="Rua das Flores" />
                <div className="two">
                  <div>
                    <label htmlFor="neighborhood">Bairro</label>
                    <input id="neighborhood" name="neighborhood" value={f.neighborhood} onChange={(e) => { auto.current.nb = false; set("neighborhood")(e.target.value); }} maxLength={60} placeholder="Centro" />
                  </div>
                  <div>
                    <label htmlFor="complement">Complemento (opcional)</label>
                    <input id="complement" name="complement" value={f.complement} onChange={(e) => set("complement")(e.target.value)} maxLength={60} />
                  </div>
                </div>
              </div>
            )}
          </fieldset>
          {err && <p className="notice bad" role="alert">{err}</p>}
          <button className={`btn${busy ? " is-busy" : ""}`} type="submit" disabled={!data.ok}>Fazer pedido e pagar com Pix</button>
          <p className="hint" style={{ textAlign: "left" }}>Na próxima tela você vê o QR Code e o código Pix copia e cola. As peças ficam reservadas para você{store.reserve_hours ? ` por ${store.reserve_hours} horas` : ""}.</p>
        </div>
        <aside className="sumbox" aria-label="Resumo do pedido">
          <h2>Resumo</h2>
          <ul className="lines compact">
            {lines.map((l) => (
              <li key={l.variant_id}>
                {l.photo && <img src={l.photo} alt="" />}
                <div className="li"><b>{l.name}</b><span className="muted">{l.option_name}: {l.label} · {l.qty} un</span></div>
                <b className="lt2">{brl((l.unit_price_cents ?? 0) * l.qty)}</b>
              </li>
            ))}
          </ul>
          <div><span>Subtotal</span><b>{brl(data.subtotal_cents)}</b></div>
          {!!data.savings_cents && <div className="saving"><span>Você economiza</span><b>{brl(data.savings_cents)}</b></div>}
          <div><span>Entrega</span><b>{brl(fee)}</b></div>
          <div className="tot"><span>Total</span><b>{brl(data.subtotal_cents + fee)}</b></div>
          <div className="contract" aria-label="Resumo da compra">
            <div><span>Pagamento</span><b>Pix (QR Code ou copia e cola)</b></div>
            <div><span>Entrega</span><b>{(store.delivery_eta || "A loja combina o dia com você").replace(/[.\s]+$/, "")}</b></div>
            <div><span>Devolução</span><b>Até 7 dias depois de receber</b></div>
            <div><span>Vendido por</span><b>{store.seller.name || store.store_name}</b></div>
          </div>
          <p className="securenote"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg><span>Seus dados são usados só para entregar o pedido. <a href="/privacidade" style={{ textDecoration: "underline" }}>Política de privacidade</a>. Você não digita senha nem cartão: o Pix é feito no app do seu banco.</span></p>
          <p className="hint" style={{ textAlign: "left" }}><a href="/sacola" style={{ textDecoration: "underline" }}>Editar a sacola</a></p>
        </aside>
      </form>
    </div>
  );
}
