"use client";
import { useCartCount } from "@/lib/cart";

export function CartLink() {
  const n = useCartCount();
  return (
    <a className="bag" href="/sacola" aria-label={`Sacola, ${n} item(ns)`}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 7h12l-1 13H7z" /><path d="M9 7a3 3 0 0 1 6 0" /></svg>
      Sacola{n > 0 && <em>{n}</em>}
    </a>
  );
}
