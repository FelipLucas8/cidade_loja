import { serverApi } from "@/lib/server";
import type { Catalog, Store } from "@/lib/types";
import { ProductCard } from "@/components/ProductCard";
import { CatalogFilters } from "@/components/CatalogFilters";
import { HeroBanner } from "@/components/HeroBanner";

export const dynamic = "force-dynamic";
type SP = Record<string, string | string[] | undefined>;
const list = (v: string | string[] | undefined) => (Array.isArray(v) ? v : v ? [v] : []);
const LIMITS = [12, 24, 48, 96];
const DEFAULT_LIMIT = 24;

export default async function Home({ searchParams }: { searchParams: Promise<SP> }) {
  const sp = await searchParams;
  const q = typeof sp.q === "string" ? sp.q : "";
  const sort = typeof sp.sort === "string" ? sp.sort : "novos";
  const cats = list(sp.category);
  const sizes = list(sp.size);
  const perPage = LIMITS.includes(Number(sp.por_pagina)) ? Number(sp.por_pagina) : DEFAULT_LIMIT;
  const pageNo = Math.max(1, Number.parseInt(typeof sp.pagina === "string" ? sp.pagina : "1", 10) || 1);

  const qs = new URLSearchParams({ limit: String(perPage), page: String(pageNo) });
  if (q) qs.set("q", q);
  if (sort !== "novos") qs.set("sort", sort);
  cats.forEach((c) => qs.append("category", c));
  sizes.forEach((c) => qs.append("size", c));

  const [store, shown] = await Promise.all([serverApi<Store>("/public/store"), serverApi<Catalog>(`/public/products?${qs}`)]);
  const facets = {
    categories: shown.facets.categories.map((name) => ({ name, n: shown.counts.categories[name] ?? 0 })),
    sizes: shown.facets.sizes.map((name) => ({ name, n: shown.counts.sizes[name] ?? 0 })),
    sizeLabel: shown.size_label || "Tamanho",
  };
  const hero = shown.featured;

  return (
    <>
      {store.hero.mode !== "text" ? (
        <HeroBanner hero={store.hero} title={store.banner_title || store.store_name} />
      ) : (
      <section className="hero">
        <div className="hero-text">
          <h1>{store.banner_title || store.store_name}</h1>
          <p>{store.banner_text || "Peças escolhidas da loja, com tamanhos e estoque em tempo real."}</p>
          <a className="btn light" href="#produtos">Ver produtos</a>
        </div>
        {hero && <div className="hero-img"><img src={hero.photo} alt={hero.name} /></div>}
      </section>
      )}
      <section className="assure" aria-label="Como funciona a compra">
        <div className="w">
          <div className="it"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 21 12 12 21 3 12z" /><path d="m9 12 3 3 3-3" /></svg><div><b>Pix com QR Code</b><span>Você paga na hora, sem cadastro</span></div></div>
          <div className="it"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg><div><b>Acompanhe cada etapa</b><span>Link no seu WhatsApp, sempre atualizado</span></div></div>
          <div className="it"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12a8 8 0 1 0 3-6.2" /><path d="M4 4v4h4" /></svg><div><b>Devolução em até 7 dias</b><span>Direito de arrependimento garantido</span></div></div>
          <div className="it"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z" /></svg><div><b>Atendimento de verdade</b><span>{store.hours || "Fale direto com a loja no WhatsApp"}</span></div></div>
        </div>
      </section>
      <div className="w" id="produtos">
        <CatalogFilters q={q} sort={sort} cats={cats} sizes={sizes} facets={facets} total={shown.total} page={shown.page} pages={shown.pages} perPage={perPage} limits={LIMITS} defaultLimit={DEFAULT_LIMIT}>
          {shown.items.length ? (
            <div className="grid">{shown.items.map((p) => <ProductCard key={p.id} p={p} />)}</div>
          ) : (
            <div className="empty">
              {shown.catalog_total ? <>Nenhum produto com esses filtros. <a href="/" style={{ textDecoration: "underline" }}>Limpar filtros</a></> : "A loja está sendo montada. Volte em breve."}
            </div>
          )}
        </CatalogFilters>
      </div>
    </>
  );
}
