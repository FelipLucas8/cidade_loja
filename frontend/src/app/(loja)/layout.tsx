import type { Metadata, Viewport } from "next";
import "@/styles/shop.css";
import "@/styles/ux.css";
import { serverApi, ServerApiError } from "@/lib/server";
import type { Store } from "@/lib/types";
import { phoneFmt } from "@/lib/format";
import { CartLink } from "@/components/CartLink";
import { StoreNotice } from "@/components/StoreNotice";
import { BrandSeal } from "@/components/BrandSeal";

export const dynamic = "force-dynamic";
export const viewport: Viewport = { themeColor: "#0A0A0A" };

export async function generateMetadata(): Promise<Metadata> {
  try {
    const s = await serverApi<Store>("/public/store");
    return { title: s.store_name, description: s.banner_text || `Loja ${s.store_name}. Pague com Pix e acompanhe a entrega pelo link.` };
  } catch {
    return { title: "Loja" };
  }
}

export default async function LojaLayout({ children }: { children: React.ReactNode }) {
  let s: Store | null = null;
  let down = "";
  try {
    s = await serverApi<Store>("/public/store");
  } catch (e) {
    down = e instanceof ServerApiError ? e.message : "A loja está fora do ar por um instante.";
  }
  if (!s) {
    return (
      <html lang="pt-BR">
        <body>
          <div className="w empty">
            <h1>{down}</h1>
          </div>
        </body>
      </html>
    );
  }
  const { seller } = s;
  const year = new Date().getFullYear();
  return (
    <html lang="pt-BR">
      <body style={{ ["--accent" as string]: s.accent }}>
        <div className="announce">
          <span>Pagamento por Pix</span>
          {s.city && <span>Entrega em {s.city}</span>}
          <span>{s.hours ? `Atendimento ${s.hours}` : s.whatsapp ? "Atendimento pelo WhatsApp" : "Acompanhe seu pedido por link"}</span>
        </div>
        <header className="head">
          <div className="w">
            <a className="logo" href="/" aria-label={`${s.store_name}, página inicial`}><BrandSeal name={s.store_name} /><span>{s.store_name}</span></a>
            <form className="search" action="/" role="search">
              <label className="sr" htmlFor="q">Buscar produtos</label>
              <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
              <input id="q" name="q" type="search" placeholder="Buscar" />
            </form>
            <nav className="links">
              {s.instagram && <a href={`https://instagram.com/${s.instagram}`} rel="noopener">Instagram</a>}
              {s.whatsapp && <a href={`https://wa.me/${s.whatsapp}`} rel="noopener">WhatsApp</a>}
              <CartLink />
            </nav>
          </div>
        </header>
        <main>{children}</main>
        {s.notice_enabled && s.notice_text && <StoreNotice text={s.notice_text} storeName={s.store_name} />}
        <footer className="foot">
          <div className="w">
            <div className="cols">
              <div className="brand">
                <a className="logo" href="/" aria-label={`${s.store_name}, página inicial`}><BrandSeal name={s.store_name} /><span>{s.store_name}</span></a>
                <p>{s.about ? (s.about.length > 140 ? s.about.slice(0, 140) + "…" : s.about) : `${s.city ? `Loja de ${s.city}. ` : ""}Compre pelo site, pague com Pix e acompanhe a entrega pelo link.`}</p>
              </div>
              <div>
                <h3>Atendimento</h3>
                <ul>
                  {s.whatsapp && <li><a href={`https://wa.me/${s.whatsapp}`} rel="noopener">WhatsApp {phoneFmt(s.whatsapp)}</a></li>}
                  {seller.email && <li><a href={`mailto:${seller.email}`}>{seller.email}</a></li>}
                  {s.instagram && <li><a href={`https://instagram.com/${s.instagram}`} rel="noopener">Instagram @{s.instagram}</a></li>}
                  {s.hours && <li>{s.hours}</li>}
                </ul>
              </div>
              <div>
                <h3>Informações</h3>
                <ul>
                  <li><a href="/perguntas-frequentes">Perguntas frequentes</a></li>
                  <li><a href="/sobre">Quem somos</a></li>
                  <li><a href="/entrega-e-trocas">Entrega, pagamento e devolução</a></li>
                  <li><a href="/privacidade">Privacidade dos seus dados</a></li>
                </ul>
              </div>
              <div>
                <h3>Compra</h3>
                <ul>
                  <li>Pix com QR Code</li>
                  <li>Acompanhamento por link</li>
                  <li>Devolução em até 7 dias</li>
                </ul>
              </div>
            </div>
            <div className="seller">
              {(seller.name || seller.doc) && (
                <>
                  <b>Vendido por {seller.name || s.store_name}</b>
                  {seller.doc && <> · {seller.doc_kind || "CPF"} {seller.doc_formatted}</>}
                  {seller.address && <> · {seller.address}</>}
                  <br />
                </>
              )}
              © {year} {s.store_name}. Preços em reais. Imagens ilustrativas podem variar um pouco da peça.{" "}
              <span className="pay">Pagamento: <span className="chip">Pix</span></span>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
