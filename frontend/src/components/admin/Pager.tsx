"use client";
import { useEffect, useState } from "react";

/** Guarda neste navegador quantos itens por página a pessoa escolheu em cada lista. */
export function usePageSize(key: string, def: number, options: number[]) {
  const [size, setSize] = useState(def);
  useEffect(() => {
    try { const v = Number(localStorage.getItem(`dever_pagesize_${key}`)); if (options.includes(v)) setSize(v); } catch { /* sem armazenamento: fica no padrão */ }
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  const choose = (n: number) => { setSize(n); try { localStorage.setItem(`dever_pagesize_${key}`, String(n)); } catch { /* ignora */ } };
  return [size, choose] as const;
}

function pageList(page: number, pages: number): (number | "…")[] {
  const keep = new Set([1, pages, page - 1, page, page + 1].filter((n) => n >= 1 && n <= pages));
  const out: (number | "…")[] = [];
  [...keep].sort((a, b) => a - b).forEach((n, i, arr) => { if (i && n - arr[i - 1] > 1) out.push("…"); out.push(n); });
  return out;
}

/** Página começa em 1. Só aparece quando há mais itens do que o menor tamanho de página. */
export function Pager({ total, page, size, options, onPage, onSize }: { total: number; page: number; size: number; options: number[]; onPage: (n: number) => void; onSize: (n: number) => void }) {
  if (total <= options[0]) return null;
  const pages = Math.max(1, Math.ceil(total / size));
  const cur = Math.min(page, pages);
  const from = (cur - 1) * size + 1;
  const to = Math.min(total, cur * size);
  return (
    <nav className="pager-a" aria-label="Paginação">
      <span className="muted small">Mostrando {from}–{to} de {total}</span>
      <label className="pager-size">Itens por página
        <select value={size} onChange={(e) => onSize(Number(e.target.value))}>{options.map((n) => <option key={n} value={n}>{n}</option>)}</select>
      </label>
      <span className="sp" />
      {pages > 1 && (
        <div className="pager-btns">
          <button type="button" className="btn ghost small" disabled={cur <= 1} onClick={() => onPage(cur - 1)}>Anterior</button>
          {pageList(cur, pages).map((n, i) => n === "…" ? <span key={`e${i}`} className="muted" aria-hidden="true">…</span> :
            <button key={n} type="button" className={`btn small${n === cur ? "" : " ghost"}`} aria-current={n === cur ? "page" : undefined} aria-label={`Página ${n}`} onClick={() => onPage(n)}>{n}</button>)}
          <button type="button" className="btn ghost small" disabled={cur >= pages} onClick={() => onPage(cur + 1)}>Próxima</button>
        </div>
      )}
    </nav>
  );
}
