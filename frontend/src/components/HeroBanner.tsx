"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Hero } from "@/lib/types";

const external = (u: string) => /^https?:\/\//i.test(u);

/** Topo da loja com imagem: banner fixo (uma imagem) ou carrossel que troca sozinho. */
export function HeroBanner({ hero, title }: { hero: Hero; title: string }) {
  const { slides } = hero;
  const many = hero.mode === "carousel" && slides.length > 1;
  const [i, setI] = useState(0);
  const [hold, setHold] = useState(false); // mouse ou foco em cima
  const [stopped, setStopped] = useState(false); // a pessoa apertou "Pausar"
  const [reduced, setReduced] = useState(false);
  const start = useRef<number | null>(null);
  const allMobile = slides.every((s) => s.mobile);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReduced(mq.matches);
    const on = () => setReduced(mq.matches);
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);

  const go = useCallback((n: number) => setI(((n % slides.length) + slides.length) % slides.length), [slides.length]);
  const playing = many && !hold && !stopped && !reduced;
  useEffect(() => {
    if (!playing) return;
    const t = setTimeout(() => go(i + 1), Math.max(3, hero.interval) * 1000);
    return () => clearTimeout(t);
  }, [playing, i, go, hero.interval]);

  const onUp = (x: number) => {
    if (start.current === null || !many) return;
    const dx = x - start.current;
    start.current = null;
    if (Math.abs(dx) > 50) go(i + (dx < 0 ? 1 : -1));
  };

  return (
    <section className={`hb${many ? " multi" : ""}`} style={{ ["--hb-mobile" as string]: allMobile ? "4 / 5" : "16 / 10" }} aria-roledescription={many ? "carrossel" : undefined} aria-label="Destaques da loja"
      onMouseEnter={() => setHold(true)} onMouseLeave={() => setHold(false)} onFocus={() => setHold(true)} onBlur={() => setHold(false)}
      onPointerDown={(e) => { start.current = e.clientX; }} onPointerUp={(e) => onUp(e.clientX)} onPointerCancel={() => { start.current = null; }}>
      <h1 className="sr">{title}</h1>
      {slides.map((s, n) => {
        const on = n === i;
        const link = s.link ? { href: s.link, ...(external(s.link) ? { target: "_blank", rel: "noopener noreferrer" } : {}) } : null;
        const tab = on ? undefined : -1;
        return (
          <div key={s.id} className={`hb-slide${on ? " on" : ""}`} role={many ? "group" : undefined} aria-roledescription={many ? "imagem" : undefined} aria-label={many ? `${n + 1} de ${slides.length}` : undefined} aria-hidden={!on}>
            <picture>
              {s.mobile && <source media="(max-width: 699px)" srcSet={s.mobile} />}
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={s.image} alt={s.title ? "" : "Destaque da loja"} draggable={false} loading={n === 0 ? "eager" : "lazy"} fetchPriority={n === 0 ? "high" : undefined} />
            </picture>
            {(s.title || s.subtitle || s.button_label) && (
              <div className="hb-copy">
                {s.title && <p className="hb-title">{s.title}</p>}
                {s.subtitle && <p className="hb-sub">{s.subtitle}</p>}
                {s.button_label && link && <a className="btn light" {...link} tabIndex={tab}>{s.button_label}</a>}
              </div>
            )}
            {link && !s.button_label && <a className="hb-cover" {...link} tabIndex={tab} aria-label={s.title || "Ver mais"} />}
          </div>
        );
      })}
      {many && (
        <div className="hb-ctl">
          <button type="button" className="hb-arrow" aria-label="Imagem anterior" onClick={() => go(i - 1)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 5-7 7 7 7" /></svg></button>
          <div className="hb-dots">
            {slides.map((s, n) => <button key={s.id} type="button" aria-label={`Ir para a imagem ${n + 1}`} aria-current={n === i} onClick={() => go(n)} />)}
          </div>
          <button type="button" className="hb-arrow" aria-label="Próxima imagem" onClick={() => go(i + 1)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 5 7 7-7 7" /></svg></button>
          {!reduced && (
            <button type="button" className="hb-arrow" aria-label={stopped ? "Retomar a troca automática" : "Pausar a troca automática"} onClick={() => setStopped((v) => !v)}>
              {stopped ? <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z" /></svg> : <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14M16 5v14" /></svg>}
            </button>
          )}
        </div>
      )}
    </section>
  );
}
