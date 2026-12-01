import type { PublicProduct } from "@/lib/types";
import { Price } from "@/components/Price";

export function ProductCard({ p }: { p: PublicProduct }) {
  return (
    <a className="card" href={`/p/${p.id}`}>
      <div className="media">
        {p.photo ? <img src={p.photo} alt={p.name} loading="lazy" /> : <div className="ph">{p.name}</div>}
        {p.badge === "Esgotado" ? <span className="badge out">Esgotado</span>
          : p.discount_pct ? <span className="badge off">-{p.discount_pct}%</span>
          : p.badge && <span className="badge">{p.badge}</span>}
      </div>
      <h3>{p.name}</h3>
      {p.category && <p className="cat">{p.category}</p>}
      <p className="price"><Price cents={p.price_cents} was={p.compare_at_cents} /></p>
      {p.sizes.length > 0 && <p className="szs">{p.sizes.join(" · ")}</p>}
    </a>
  );
}
