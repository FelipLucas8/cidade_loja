"use client";
import { brl, parseMoney } from "@/lib/format";
import { MaskedInput } from "@/components/MaskedInput";

/** Campo "Preço original (riscado)" com a prévia de como o desconto aparece na loja. */
export function DiscountField({ value, onValue }: { value: string; onValue: (v: string) => void }) {
  return <div><label htmlFor="compare">Preço original, riscado (R$)</label><MaskedInput mask="money" id="compare" value={value} onValue={onValue} placeholder="opcional" /></div>;
}

export function DiscountHint({ price, value }: { price: string; value: string }) {
  const p = parseMoney(price), c = parseMoney(value);
  let body: React.ReactNode;
  if (!value || !c) body = "Opcional. Preencha para mostrar o preço antigo riscado e a porcentagem de desconto na loja. O cliente sempre paga o preço de venda.";
  else if (c <= p) body = <span style={{ color: "var(--bad)" }}>O preço original precisa ser maior que o preço de venda.</span>;
  else body = <span>Na loja: <s className="muted">{brl(c)}</s> <b>{brl(p)}</b> <span style={{ color: "var(--ok)", fontWeight: 600 }}>· {Math.max(1, Math.round((1 - p / c) * 100))}% de desconto</span></span>;
  return <p id="compare-hint" className="muted small" style={{ margin: "6px 0 0", maxWidth: "72ch" }}>{body}</p>;
}
