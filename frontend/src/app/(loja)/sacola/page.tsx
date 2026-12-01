"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { cart, useCart } from "@/lib/cart";
import { brl } from "@/lib/format";
import type { CartCheck } from "@/lib/types";
import { Price } from "@/components/Price";
import { Steps } from "@/components/Steps";

export default function Sacola() {
  const items = useCart();
  const [data, setData] = useState<CartCheck | null>(null);
  const [err, setErr] = useState("");
  const key = JSON.stringify(items);

  useEffect(() => {
    if (!items.length) { setData({ lines: [], subtotal_cents: 0, ok: false }); return; }
    let live = true;
    api<CartCheck>("/public/cart/check", { json: { lines: items } })
      .then((d) => { if (live) { setData(d); setErr(""); } })
      .catch((e) => live && setErr(e.message));
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  if (err) return <div className="w narrow"><h1 className="ptitle">Sacola</h1><div className="empty">{err}</div></div>;
  if (!data) return <div className="w narrow"><h1 className="ptitle">Sacola</h1><Steps at={1} /><div className="empty">Carregando…</div></div>;

  const lines = data.lines;
  return (
    <div className="w narrow">
      <h1 className="ptitle">Sacola</h1>
      <Steps at={1} />
      {lines.length ? (
        <>
          <ul className="lines">
            {lines.map((l) => (
              <li key={l.variant_id}>
                <a className="lt" href={l.product_id ? `/p/${l.product_id}` : "#"}>{l.photo ? <img src={l.photo} alt={l.name} /> : <span className="ph">sem foto</span>}</a>
                <div className="li">
                  {l.name ? <a href={`/p/${l.product_id}`}><b>{l.name}</b></a> : <b>Produto indisponível</b>}
                  {l.label && <span className="muted">{l.option_name}: {l.label}</span>}
                  {l.ok && l.unit_price_cents != null && <span className="price"><Price cents={l.unit_price_cents} was={l.compare_at_cents} /></span>}
                  {l.problem && <span className="err" role="alert" style={{ color: "var(--bad)", fontSize: 14 }}>{l.problem}</span>}
                  <div className="lact">
                    {l.ok || (l.available ?? 0) > 0 ? (
                      <select aria-label="Quantidade" value={Math.min(l.qty, Math.min(l.available ?? 1, cart.max))} onChange={(e) => cart.set(l.variant_id, Number(e.target.value))}>
                        {Array.from({ length: Math.max(1, Math.min(l.available ?? 1, cart.max)) }, (_, i) => i + 1).map((n) => <option key={n}>{n}</option>)}
                      </select>
                    ) : null}
                    <button className="lnk" type="button" onClick={() => cart.remove(l.variant_id)}>Remover</button>
                  </div>
                </div>
                <b className="lt2">{l.ok && l.unit_price_cents != null ? brl(l.unit_price_cents * l.qty) : ""}</b>
              </li>
            ))}
          </ul>
          <div className="sumbox">
            <div><span>Subtotal</span><b>{brl(data.subtotal_cents)}</b></div>
            {!!data.savings_cents && <div className="saving"><span>Você economiza</span><b>{brl(data.savings_cents)}</b></div>}
            <p className="hint" style={{ textAlign: "left" }}>A entrega é calculada na próxima etapa.</p>
            {data.ok ? <a className="btn" href="/finalizar">Continuar para o pagamento</a> : <p className="err" role="alert">Ajuste os itens com aviso para continuar.</p>}
            <a className="btn line" href="/" style={{ marginTop: 10 }}>Continuar comprando</a>
          </div>
        </>
      ) : (
        <div className="empty">Sua sacola está vazia.<br /><br /><a className="btn" href="/">Ver produtos</a></div>
      )}
    </div>
  );
}
