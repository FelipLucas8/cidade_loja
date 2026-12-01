"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { cart } from "@/lib/cart";
import type { PublicProduct, Store } from "@/lib/types";

export function BuyBox({ p, store }: { p: PublicProduct; store: Store }) {
  const router = useRouter();
  const variants = p.variants ?? [];
  const [vid, setVid] = useState<number | null>(variants.length === 1 && variants[0].available > 0 ? variants[0].id : null);
  const [qty, setQty] = useState(1);
  const [err, setErr] = useState("");
  const [added, setAdded] = useState(false);
  const sel = variants.find((v) => v.id === vid);
  const max = Math.min(sel?.available ?? 1, cart.max);
  const label1 = p.option_names[0] || "Tamanho";

  function pick(id: number) {
    setVid(id); setErr(""); setAdded(false);
    const v = variants.find((x) => x.id === id);
    setQty((q) => Math.min(q, Math.min(v?.available ?? 1, cart.max)));
  }
  function submit(buy: boolean) {
    if (!sel) { setErr("Escolha uma opção para continuar."); return; }
    cart.add(sel.id, qty);
    if (buy) router.push("/sacola");
    else setAdded(true);
  }
  const ask = () => {
    const text = `Olá! Tenho uma dúvida sobre ${p.name}${sel ? ` (${sel.label})` : ""}.`;
    return `https://wa.me/${store.whatsapp}?text=${encodeURIComponent(text)}`;
  };

  if (!p.available) {
    return <><p><span className="btn off">Esgotado</span></p><p className="hint">Esse produto acabou. Fale com a loja para saber se vai chegar mais.</p></>;
  }
  return (
    <form onSubmit={(e) => { e.preventDefault(); submit(true); }} noValidate>
      <h2>{label1} {variants.length > 1 && <span>Escolha um</span>}</h2>
      <div className="sizes" role="radiogroup" aria-label={label1}>
        {variants.map((v) => (
          <span key={v.id} style={{ display: "contents" }}>
            <input type="radio" name="variant_id" id={`sz${v.id}`} value={v.id} checked={vid === v.id} disabled={v.available === 0} onChange={() => pick(v.id)} />
            <label htmlFor={`sz${v.id}`}>
              {v.label}
              {v.available === 1 ? <small>última peça</small> : v.available > 0 && v.available <= 2 ? <small>últimas {v.available}</small> : null}
            </label>
          </span>
        ))}
      </div>
      <p className="err" role="alert">{err}</p>
      <div className="qtyrow">
        <label htmlFor="qty">Quantidade</label>
        <select id="qty" value={qty} onChange={(e) => setQty(Number(e.target.value))}>
          {Array.from({ length: Math.max(1, max) }, (_, i) => i + 1).map((n) => <option key={n}>{n}</option>)}
        </select>
      </div>
      <button className="btn" type="submit">Comprar agora</button>
      <button className="btn line" type="button" style={{ marginTop: 10 }} onClick={() => submit(false)}>Adicionar à sacola</button>
      {added && <p className="hint" role="status">Adicionado à sacola. <a href="/sacola" style={{ textDecoration: "underline" }}>Ver sacola</a></p>}
      <p className="hint">Compra sem cadastro. Você paga com Pix e acompanha a entrega por um link no seu WhatsApp.</p>
      {store.whatsapp && <p className="hint"><a href={ask()} target="_blank" rel="noopener" style={{ textDecoration: "underline" }}>Tirar uma dúvida pelo WhatsApp</a></p>}
    </form>
  );
}
