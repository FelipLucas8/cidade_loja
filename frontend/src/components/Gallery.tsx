"use client";
import { useCallback, useEffect, useRef, useState } from "react";

const Icon = ({ d }: { d: string }) => <svg viewBox="0 0 24 24" aria-hidden="true"><path d={d} /></svg>;

export function Gallery({ photos, name }: { photos: string[]; name: string }) {
  const n = photos.length;
  const track = useRef<HTMLDivElement>(null);
  const [cur, setCur] = useState(0);
  const [lb, setLb] = useState<number | null>(null);
  const curRef = useRef(0);
  curRef.current = cur;

  const go = useCallback((i: number, instant = false) => {
    const t = track.current;
    if (!t) return;
    const k = Math.max(0, Math.min(n - 1, i));
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    t.scrollTo({ left: k * t.clientWidth, behavior: instant || reduce ? "auto" : "smooth" });
    setCur(k);
  }, [n]);

  useEffect(() => {
    const t = track.current;
    if (!t) return;
    let raf = 0;
    const onScroll = () => {
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        const i = Math.round(t.scrollLeft / Math.max(1, t.clientWidth));
        if (i >= 0 && i < n) setCur(i);
      });
    };
    const onResize = () => go(curRef.current, true);
    t.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onResize);
    return () => { t.removeEventListener("scroll", onScroll); window.removeEventListener("resize", onResize); };
  }, [n, go]);

  // ampliar: teclado, trava de rolagem
  useEffect(() => {
    if (lb === null) return;
    document.body.classList.add("lb-lock");
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setLb(null);
      else if (e.key === "ArrowLeft") setLb((x) => (x === null ? x : (x - 1 + n) % n));
      else if (e.key === "ArrowRight") setLb((x) => (x === null ? x : (x + 1) % n));
    };
    document.addEventListener("keydown", onKey);
    return () => { document.body.classList.remove("lb-lock"); document.removeEventListener("keydown", onKey); };
  }, [lb, n]);

  if (n === 0) {
    return <div className="car"><div className="car-stage"><div className="car-track"><figure className="slide"><div className="ph">Sem foto</div></figure></div></div></div>;
  }
  return (
    <div className="car" role="region" aria-roledescription="carrossel" aria-label={`Fotos de ${name}`}>
      {n > 1 && (
        <div className="car-thumbs">
          <div className="car-thumbs-in" role="tablist" aria-label="Escolher foto">
            {photos.map((src, i) => (
              <button key={src + i} type="button" className={`car-thumb${i === cur ? " on" : ""}`} role="tab" aria-selected={i === cur} aria-label={`Foto ${i + 1} de ${n}`} onClick={() => go(i)}>
                <img src={src} alt="" width={84} height={105} loading="lazy" decoding="async" />
              </button>
            ))}
          </div>
        </div>
      )}
      <div className="car-stage">
        <div
          className="car-track" ref={track} tabIndex={0} aria-live="polite"
          onKeyDown={(e) => {
            if (e.key === "ArrowLeft") { e.preventDefault(); go(cur - 1); }
            else if (e.key === "ArrowRight") { e.preventDefault(); go(cur + 1); }
            else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setLb(cur); }
          }}
        >
          {photos.map((src, i) => (
            <figure className="slide" key={src + i} role="group" aria-roledescription="foto" aria-label={`${i + 1} de ${n}`} onClick={() => setLb(i)}>
              <img src={src} alt={`${name}, foto ${i + 1}`} width={1080} height={1350} loading={i === 0 ? "eager" : "lazy"} decoding="async" draggable={false} />
            </figure>
          ))}
        </div>
        <button type="button" className="car-zoom" aria-label="Ampliar a foto" onClick={() => setLb(cur)}>
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5M11 8v6M8 11h6" /></svg>
        </button>
        {n > 1 && (
          <>
            <button type="button" className="car-nav prev" aria-label="Foto anterior" disabled={cur === 0} onClick={() => go(cur - 1)}><Icon d="m15 5-7 7 7 7" /></button>
            <button type="button" className="car-nav next" aria-label="Próxima foto" disabled={cur === n - 1} onClick={() => go(cur + 1)}><Icon d="m9 5 7 7-7 7" /></button>
            <span className="car-count" aria-hidden="true">{cur + 1} / {n}</span>
            <div className="car-dots" aria-hidden="true">{photos.map((_, i) => <i key={i} className={i === cur ? "on" : ""} />)}</div>
          </>
        )}
      </div>
      {lb !== null && (
        <div className="lb open" role="dialog" aria-modal="true" aria-label="Foto ampliada" onClick={(e) => { if (e.target === e.currentTarget) setLb(null); }}>
          <img className="lb-img" src={photos[lb]} alt={`${name}, foto ${lb + 1}`} draggable={false} />
          <button type="button" className="x" aria-label="Fechar" autoFocus onClick={() => setLb(null)}><Icon d="M6 6l12 12M18 6 6 18" /></button>
          {n > 1 && (
            <>
              <button type="button" className="p" aria-label="Foto anterior" onClick={(e) => { e.stopPropagation(); setLb((lb - 1 + n) % n); go((lb - 1 + n) % n, true); }}><Icon d="m15 5-7 7 7 7" /></button>
              <button type="button" className="n" aria-label="Próxima foto" onClick={(e) => { e.stopPropagation(); setLb((lb + 1) % n); go((lb + 1) % n, true); }}><Icon d="m9 5 7 7-7 7" /></button>
              <span className="lb-count" aria-hidden="true">{lb + 1} / {n}</span>
            </>
          )}
        </div>
      )}
    </div>
  );
}
