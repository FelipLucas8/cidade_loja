import type { Store } from "@/lib/types";
import { phoneFmt, brl } from "@/lib/format";

type Slug = "sobre" | "entrega" | "privacidade";
const TITLES: Record<Slug, string> = { sobre: "Quem somos", entrega: "Entrega, pagamento e devolução", privacidade: "Privacidade dos seus dados" };
export const policyTitle = (s: Slug) => TITLES[s];

export function PolicyPage({ slug, s }: { slug: Slug; s: Store }) {
  const { seller } = s;
  const doc = seller.doc ? `${seller.doc_kind || "CPF"} ${seller.doc_formatted}` : "";
  const eta = (s.delivery_eta || "A loja combina o dia da entrega com você").replace(/[.\s]+$/, "");
  const link = { textDecoration: "underline" } as const;
  return (
    <div className="w">
      <div className="pagehead">
        <h1>{TITLES[slug]}</h1>
        <p>{slug === "sobre" ? `Quem está por trás da ${s.store_name} e como a gente trabalha.` : slug === "entrega" ? "Tudo o que você precisa saber antes de comprar, em português claro." : "Quais dados pedimos, para quê usamos e como você pode pedir a exclusão."}</p>
      </div>
      <div className="pageside">
        <article className="prose">
          {slug === "sobre" && (
            <>
              {s.about ? s.about.split("\n").filter((x) => x.trim()).map((x, i) => <p key={i}>{x}</p>) : <p>A {s.store_name} é uma loja{s.city ? ` de ${s.city}` : ""} que vende pela internet com um processo simples: você escolhe, paga com Pix e acompanha o pedido pelo celular.</p>}
              <h2>Quem vende</h2>
              <p>{seller.name ? <><b>{seller.name}</b>{doc && `, ${doc}`}.</> : "A identificação do vendedor será informada em breve."}{seller.address && ` Endereço: ${seller.address}.`}</p>
              <h2>Como funciona a compra</h2>
              <ul><li>Você escolhe o tamanho e coloca na sacola. Não precisa criar conta.</li><li>Informa nome, WhatsApp e endereço. Conferimos o CEP.</li><li>Paga com Pix pelo QR Code ou pelo código copia e cola.</li><li>Depois que o pagamento é conferido, você acompanha cada etapa pelo link do pedido.</li></ul>
              <h2>Fale com a gente</h2>
              <p>
                {s.whatsapp && <>WhatsApp: <a href={`https://wa.me/${s.whatsapp}`} rel="noopener" style={link}>{phoneFmt(s.whatsapp)}</a>. </>}
                {seller.email && <>E-mail: <a href={`mailto:${seller.email}`} style={link}>{seller.email}</a>. </>}
                {s.instagram && <>Instagram: <a href={`https://instagram.com/${s.instagram}`} rel="noopener" style={link}>@{s.instagram}</a>. </>}
                {s.hours && <>Atendimento: {s.hours}.</>}
              </p>
            </>
          )}
          {slug === "entrega" && (
            <>
              <h2>Preço e pagamento</h2>
              <p>O valor da entrega aparece antes de você finalizar. O total que você vê na tela é o total que você paga: {s.delivery_fee_cents ? `a entrega custa ${brl(s.delivery_fee_cents)}` : "a entrega não tem custo"}.</p>
              <p>O pagamento é feito por <b>Pix</b>. Você paga pelo QR Code ou pelo código copia e cola, e a loja confere o pagamento no banco. Quando confirma, o pedido muda para &quot;Pagamento confirmado&quot; no seu link.</p>
              <p>As peças ficam reservadas para você por {s.reserve_hours || 24} horas. Se o pagamento não aparecer nesse prazo, o pedido é cancelado e as peças voltam para a loja.</p>
              <h2>Entrega</h2>
              <p>{eta}.{s.city && ` Entregamos em ${s.city}${s.delivery_city_only ? ", por enquanto só nessa cidade" : ""}.`} Você acompanha o dia previsto e quem está levando no link do pedido.</p>
              {s.pickup_enabled && <p>Também é possível retirar na loja{s.pickup_address ? `: ${s.pickup_address}` : ""}.</p>}
              <h2>Devolução e arrependimento</h2>
              <p>Você pode desistir da compra em até <b>7 dias corridos depois de receber</b> o produto, sem precisar explicar o motivo. Isso é um direito previsto no Código de Defesa do Consumidor (art. 49) para compras feitas fora da loja.</p>
              <ul><li>Abra o link do seu pedido e use o botão <b>&quot;Quero devolver&quot;</b>. A loja recebe o aviso na hora.</li><li>A loja entra em contato pelo WhatsApp para combinar como a peça volta.</li><li>A peça precisa estar sem uso, com etiqueta e na embalagem original.</li><li>Confirmada a devolução, o valor pago é reembolsado pelo mesmo meio, o Pix.</li></ul>
              {s.policy && <><h2>Outras informações da loja</h2><p>{s.policy}</p></>}
              <p className="note">Produto com defeito: fale com a loja pelo WhatsApp que a gente resolve. Os direitos do consumidor seguem valendo.</p>
            </>
          )}
          {slug === "privacidade" && (
            <>
              <h2>Quais dados pedimos</h2>
              <p>Para entregar seu pedido, pedimos <b>nome, WhatsApp e endereço</b> (CEP, rua, número, bairro). Não pedimos senha nem criamos conta para você. Não guardamos dados de cartão: o pagamento é por Pix, direto na sua conta bancária.</p>
              <h2>Para que usamos</h2>
              <ul><li>Separar e entregar o seu pedido.</li><li>Avisar você sobre o andamento do pedido.</li><li>Cumprir obrigações legais da venda.</li></ul>
              <p>Não vendemos nem compartilhamos seus dados com terceiros para propaganda. Podemos usar a ajuda de quem entrega apenas com o que é necessário para levar o pedido até você.</p>
              <h2>Seus direitos</h2>
              <p>Você pode pedir para ver, corrigir ou apagar seus dados a qualquer momento (Lei Geral de Proteção de Dados, LGPD). É só falar com a loja{s.whatsapp && ` pelo WhatsApp ${phoneFmt(s.whatsapp)}`}{seller.email && ` ou pelo e-mail ${seller.email}`}.</p>
              <h2>Cookies e armazenamento</h2>
              <p>Guardamos no seu aparelho apenas a sacola de compras enquanto você navega. Não usamos cookies de propaganda.</p>
              <p className="note">Responsável pelos dados: {seller.name || s.store_name}{doc && `, ${doc}`}.</p>
            </>
          )}
        </article>
        <aside className="card-contact" aria-label="Contato">
          <h2>Ficou com dúvida?</h2>
          <p>A gente responde por aqui.</p>
          {s.whatsapp && <a className="btn wa" href={`https://wa.me/${s.whatsapp}`} rel="noopener">Chamar no WhatsApp</a>}
          <dl style={{ margin: 0 }}>
            {s.hours && <><dt>Atendimento</dt><dd>{s.hours}</dd></>}
            {seller.email && <><dt>E-mail</dt><dd>{seller.email}</dd></>}
            {seller.address && <><dt>Endereço</dt><dd>{seller.address}</dd></>}
          </dl>
        </aside>
      </div>
    </div>
  );
}
