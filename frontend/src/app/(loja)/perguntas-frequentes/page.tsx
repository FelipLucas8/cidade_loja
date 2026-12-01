import type { Metadata } from "next";
import { serverApi } from "@/lib/server";
import { phoneFmt } from "@/lib/format";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Perguntas frequentes" };

interface Faq { items: { question: string; answer: string }[]; contact: { store_name: string; whatsapp: string; instagram: string; hours: string; email: string; address: string; city: string } }

export default async function Page() {
  const f = await serverApi<Faq>("/public/faq");
  const c = f.contact;
  const ld = { "@context": "https://schema.org", "@type": "FAQPage", mainEntity: f.items.map((i) => ({ "@type": "Question", name: i.question, acceptedAnswer: { "@type": "Answer", text: i.answer } })) };
  return (
    <div className="w">
      <div className="pagehead">
        <h1>Perguntas frequentes</h1>
        <p>As dúvidas mais comuns sobre comprar, pagar, receber e trocar na {c.store_name}.</p>
      </div>
      <div className="pageside">
        <div className="faq">
          {f.items.map((i, n) => (
            <details key={n}>
              <summary>{i.question}</summary>
              <p>{i.answer}</p>
            </details>
          ))}
        </div>
        <aside className="card-contact" aria-label="Contato">
          <h2>Não encontrou sua resposta?</h2>
          <p>Fale com a gente, respondemos por aqui.</p>
          {c.whatsapp && <a className="btn wa" href={`https://wa.me/${c.whatsapp}?text=${encodeURIComponent(`Olá! Tenho uma dúvida sobre a ${c.store_name}.`)}`} rel="noopener">Chamar no WhatsApp</a>}
          <dl style={{ margin: 0 }}>
            {c.whatsapp && <><dt>WhatsApp</dt><dd>{phoneFmt(c.whatsapp)}</dd></>}
            {c.hours && <><dt>Atendimento</dt><dd>{c.hours}</dd></>}
            {c.email && <><dt>E-mail</dt><dd>{c.email}</dd></>}
            {c.instagram && <><dt>Instagram</dt><dd>@{c.instagram}</dd></>}
            {c.address && <><dt>Endereço</dt><dd>{c.address}</dd></>}
          </dl>
        </aside>
      </div>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(ld).replace(/</g, "\\u003c") }} />
    </div>
  );
}
