import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { serverApi, ServerApiError } from "@/lib/server";
import type { PublicProduct, Store } from "@/lib/types";
import { brl } from "@/lib/format";
import { Price } from "@/components/Price";
import { Gallery } from "@/components/Gallery";
import { BuyBox } from "@/components/BuyBox";
import { RelatedCarousel } from "@/components/RelatedCarousel";

export const dynamic = "force-dynamic";

async function load(id: string) {
  try {
    return await serverApi<PublicProduct>(`/public/products/${Number(id) || 0}`);
  } catch (e) {
    if (e instanceof ServerApiError && e.status === 404) return null;
    throw e;
  }
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const p = await load((await params).id);
  if (!p) return { title: "Produto não encontrado" };
  return { title: p.name, description: `${brl(p.price_cents)}${p.description ? " · " + p.description.slice(0, 120) : ""}`, openGraph: p.photos?.[0] ? { images: [p.photos[0]] } : undefined };
}

export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const [p, s] = await Promise.all([load((await params).id), serverApi<Store>("/public/store")]);
  if (!p) notFound();
  const label1 = p.option_names[0] || "Tamanho";
  return (
    <div className="w">
      <nav className="crumb" aria-label="Você está em">
        <a href="/">Loja</a>
        {p.category && <> / <a href={`/?category=${encodeURIComponent(p.category)}`}>{p.category}</a></>}
        {" / "}{p.name}
      </nav>
      <div className="pdp">
        <Gallery photos={p.photos ?? []} name={p.name} />
        <div className="buy">
          {(p.brand || p.category) && <p className="cat">{p.brand || p.category}</p>}
          <h1>{p.name}</h1>
          <div className="price"><Price cents={p.price_cents} was={p.compare_at_cents} pct={p.discount_pct} showPct />{p.compare_at_cents ? <small className="save">Você economiza {brl(p.compare_at_cents - p.price_cents)}</small> : null}</div>
          <BuyBox p={p} store={s} />
          <div className="acc">
            {p.description && <details open><summary>Descrição</summary><div className="in">{p.description}</div></details>}
            <details>
              <summary>Como comprar</summary>
              <div className="in"><ol>
                <li>Escolha a opção ({label1.toLowerCase()}).</li>
                <li>Toque em &quot;Comprar agora&quot; e preencha nome, WhatsApp e endereço.</li>
                <li>Pague com Pix pelo QR Code ou pelo código copia e cola.</li>
                <li>A loja confirma o pagamento e você acompanha cada etapa da entrega pelo link.</li>
              </ol></div>
            </details>
            <div className="safe"><ul>
              <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 21 12 12 21 3 12z" /><path d="m9 12 3 3 3-3" /></svg><div><b>Pague com Pix</b><span>QR Code na tela, sem criar conta. A loja confirma seu pagamento.</span></div></li>
              <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h11v9H3z" /><path d="M14 10h4l3 3v3h-7z" /><circle cx="7" cy="18" r="1.6" /><circle cx="17" cy="18" r="1.6" /></svg><div><b>Entrega{s.city ? ` em ${s.city}` : ""}</b><span>{s.delivery_eta || "A loja combina o dia da entrega com você."}</span></div></li>
              <li><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg><div><b>Acompanhe o pedido</b><span>Você recebe um link para ver cada etapa, da separação à entrega.</span></div></li>
              <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12a8 8 0 1 0 3-6.2" /><path d="M4 4v4h4" /></svg><div><b>Devolução em até 7 dias</b><span>Depois de receber, se não gostar, é só pedir pelo link do pedido.</span></div></li>
            </ul></div>
            <p className="soldby">Vendido por <b>{s.seller.name || s.store_name}</b>. <a href="/entrega-e-trocas">Entrega e devolução</a> · <a href="/sobre">Quem somos</a></p>
            {s.policy && <details><summary>Trocas e entrega</summary><div className="in">{s.policy}</div></details>}
          </div>
        </div>
      </div>
      {p.related && p.related.length > 0 && (
        <section className="more"><h2>Você também pode gostar</h2><RelatedCarousel items={p.related} /></section>
      )}
    </div>
  );
}
