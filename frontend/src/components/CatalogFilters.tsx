"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, useTransition } from "react";

interface Props {
  q: string; sort: string; cats: string[]; sizes: string[];
  facets: { categories: { name: string; n: number }[]; sizes: { name: string; n: number }[]; sizeLabel: string };
  total: number; page: number; pages: number; perPage: number; limits: number[]; defaultLimit: number;
  children: React.ReactNode;
}

/** 1 … 4 5 6 … 20 */
function pageList(page: number, pages: number): (number | "…")[] {
  const keep = new Set([1, pages, page - 1, page, page + 1].filter((n) => n >= 1 && n <= pages));
  const out: (number | "…")[] = [];
  [...keep].sort((a, b) => a - b).forEach((n, i, arr) => { if (i && n - arr[i - 1] > 1) out.push("…"); out.push(n); });
  return out;
}

export function CatalogFilters({ q, sort: sort0, cats: cats0, sizes: sizes0, facets, total, page, pages, perPage, limits, defaultLimit, children }: Props) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [pending, start] = useTransition();
  // estado local: o clique aparece na hora, a lista atualiza quando o servidor responde
  const [sort, setSort] = useState(sort0);
  const [cats, setCats] = useState(cats0);
  const [sizes, setSizes] = useState(sizes0);
  useEffect(() => { setSort(sort0); setCats(cats0); setSizes(sizes0); }, [sort0, cats0.join("|"), sizes0.join("|")]); // eslint-disable-line react-hooks/exhaustive-deps

  /** Endereço da lista para um conjunto de escolhas. Mudar filtro, ordem ou itens por página volta para a página 1. */
  function url(next: { sort?: string; cats?: string[]; sizes?: string[]; page?: number; limit?: number }) {
    const p = new URLSearchParams();
    if (q) p.set("q", q);
    const s = next.sort ?? sort;
    if (s && s !== "novos") p.set("sort", s);
    (next.cats ?? cats).forEach((c) => p.append("category", c));
    (next.sizes ?? sizes).forEach((c) => p.append("size", c));
    const lim = next.limit ?? perPage;
    if (lim !== defaultLimit) p.set("por_pagina", String(lim));
    if (next.page && next.page > 1) p.set("pagina", String(next.page));
    const qs = p.toString();
    return qs ? `/?${qs}#produtos` : "/#produtos";
  }
  function go(next: { sort?: string; cats?: string[]; sizes?: string[]; limit?: number }) {
    if (next.sort !== undefined) setSort(next.sort);
    if (next.cats) setCats(next.cats);
    if (next.sizes) setSizes(next.sizes);
    start(() => router.push(url(next), { scroll: false }));
  }
  const toggle = (list: string[], v: string) => (list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);
  const active = cats.length > 0 || sizes.length > 0 || !!q;

  return (
    <>
      <div className="bar">
        <h2>Produtos <span className="count">({total})</span>{pending && <span className="muted small"> atualizando…</span>}</h2>
        <button type="button" className="openfilters" onClick={() => setOpen(!open)} aria-expanded={open}>Filtrar</button>
        <label className="sort perpage">
          <span>Por página</span>
          <select value={perPage} aria-label="Produtos por página" onChange={(e) => go({ limit: Number(e.target.value) })}>
            {limits.map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
        <label className="sort ord">
          <span className="sr">Ordenar por</span>
          <select value={sort} aria-label="Ordenar por" onChange={(e) => go({ sort: e.target.value })}>
            <option value="novos">Novidades</option>
            <option value="menor">Menor preço</option>
            <option value="maior">Maior preço</option>
          </select>
        </label>
      </div>
      <div className="listing">
      <aside className={`filters ${open ? "open" : ""}`} id="flt" aria-label="Filtros">
        {active && <a className="clear" href="/#produtos">Limpar filtros</a>}
        {facets.categories.length > 0 && (
          <div className="fg">
            <h3>Categoria</h3>
            {facets.categories.map((c) => (
              <label key={c.name}>
                <input type="checkbox" checked={cats.includes(c.name)} onChange={() => go({ cats: toggle(cats, c.name) })} />
                {c.name}<span className="n">{c.n}</span>
              </label>
            ))}
          </div>
        )}
        {facets.sizes.length > 0 && (
          <div className="fg">
            <h3>{facets.sizeLabel}</h3>
            {facets.sizes.map((c) => (
              <label key={c.name}>
                <input type="checkbox" checked={sizes.includes(c.name)} onChange={() => go({ sizes: toggle(sizes, c.name) })} />
                {c.name}<span className="n">{c.n}</span>
              </label>
            ))}
          </div>
        )}
      </aside>
      <div>
        {children}
        {pages > 1 && (
          <nav className="pager" aria-label="Páginas de produtos">
            <span className="muted small">Página {page} de {pages}</span>
            <div className="pg">
              {page > 1 ? <Link href={url({ page: page - 1 })} rel="prev" className="pgb">Anterior</Link> : <span className="pgb off" aria-disabled="true">Anterior</span>}
              {pageList(page, pages).map((n, i) => n === "…" ? <span key={`e${i}`} className="pge" aria-hidden="true">…</span> :
                <Link key={n} href={url({ page: n })} className={`pgn${n === page ? " on" : ""}`} aria-current={n === page ? "page" : undefined} aria-label={`Página ${n}`}>{n}</Link>)}
              {page < pages ? <Link href={url({ page: page + 1 })} rel="next" className="pgb">Próxima</Link> : <span className="pgb off" aria-disabled="true">Próxima</span>}
            </div>
          </nav>
        )}
      </div>
      </div>
    </>
  );
}
