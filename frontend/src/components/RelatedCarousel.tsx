"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { PublicProduct } from "@/lib/types";
import { ProductCard } from "@/components/ProductCard";

/** Carrossel de produtos parecidos: os mais próximos vêm primeiro e o resto da vitrine completa a fila. */
export function RelatedCarousel({ items }: { items: PublicProduct[] }) {
  const track = useRef<HTMLUListElement>(null);
  const [edge, setEdge] = useState({ start: true, end: false });

  const measure = useCallback(() => {
    const el = track.current;
    if (!el) return;
    setEdge({ start: el.scrollLeft <= 4, end: el.scrollLeft + el.clientWidth >= el.scrollWidth - 4 });
  }, []);

  useEffect(() => {
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [measure, items.length]);

  const go = (dir: 1 | -1) => {
    const el = track.current;
    if (!el) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.scrollBy({ left: dir * el.clientWidth * 0.9, behavior: reduce ? "auto" : "smooth" });
  };

  return (
    <div className="rel" role="region" aria-roledescription="carrossel" aria-label="Produtos parecidos">
      <ul className="rel-track" ref={track} onScroll={measure}>
        {items.map((r) => <li key={r.id}><ProductCard p={r} /></li>)}
      </ul>
      {items.length > 2 && (
        <>
          <button type="button" className="rel-nav prev" aria-label="Ver produtos anteriores" disabled={edge.start} onClick={() => go(-1)}>
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6" /></svg>
          </button>
          <button type="button" className="rel-nav next" aria-label="Ver mais produtos" disabled={edge.end} onClick={() => go(1)}>
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6" /></svg>
          </button>
        </>
      )}
    </div>
  );
}
