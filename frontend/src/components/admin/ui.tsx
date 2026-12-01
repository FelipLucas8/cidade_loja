"use client";
import { useRef } from "react";

export function Head({ title, sub, children }: { title: string; sub?: string; children?: React.ReactNode }) {
  return (
    <div className="head">
      <div><h1>{title}</h1>{sub && <p>{sub}</p>}</div>
      {children}
    </div>
  );
}

export function Loading({ error, loading }: { error: string; loading: boolean }) {
  if (error) return <div className="flash err" role="alert">{error}</div>;
  if (loading) return <p className="muted">Carregando…</p>;
  return null;
}

export function Thumb({ src, sm = true }: { src?: string; sm?: boolean }) {
  return src ? <img className={`thumb ${sm ? "sm" : ""}`} src={src} alt="" /> : null;
}

export function Bars({ series }: { series: { label: string; value: number }[] }) {
  const max = Math.max(1, ...series.map((s) => s.value));
  const w = 1000, h = 180, n = series.length, bw = w / n;
  return (
    <svg viewBox={`0 0 ${w} ${h + 22}`} role="img" aria-label="Vendas por dia" style={{ width: "100%", height: "auto" }}>
      {series.map((s, i) => {
        const bh = Math.round((s.value / max) * h);
        return (
          <g key={i}>
            <rect x={i * bw + bw * 0.12} y={h - bh} width={bw * 0.76} height={Math.max(bh, s.value ? 2 : 0)} rx={3} fill="var(--accent)" opacity={s.value ? 0.9 : 0.12}>
              <title>{`${s.label}: R$ ${(s.value / 100).toFixed(2).replace(".", ",")}`}</title>
            </rect>
            {(i === 0 || i === n - 1 || i % Math.ceil(n / 6) === 0) && <text x={i * bw + bw / 2} y={h + 16} fontSize="13" textAnchor="middle" fill="var(--muted)">{s.label}</text>}
          </g>
        );
      })}
      {series.every((s) => s.value === 0) && <text x={w / 2} y={h / 2} textAnchor="middle" fill="var(--muted)" fontSize="16">Sem vendas neste período</text>}
    </svg>
  );
}

/** Foto enviada pelo celular ou computador. */
export function FilePick({ label, onFiles, busy }: { label: string; onFiles: (f: File[]) => void; busy?: boolean }) {
  const ref = useRef<HTMLInputElement>(null);
  return (
    <>
      <input ref={ref} type="file" accept="image/*" multiple hidden onChange={(e) => { const f = Array.from(e.target.files ?? []); e.target.value = ""; if (f.length) onFiles(f); }} />
      <button type="button" className={`btn ghost${busy ? " is-busy" : ""}`} onClick={() => ref.current?.click()}>{label}</button>
    </>
  );
}
