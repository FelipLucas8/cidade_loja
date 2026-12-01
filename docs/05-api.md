# API

Prefixo: `/api/v1`. Respostas em JSON. Erros vêm como `{"detail": "mensagem em português"}`.
Em desenvolvimento a documentação interativa abre em `http://localhost:8000/api/v1/docs`
(desligada quando `COOKIE_SECURE=1`).

**Autenticação:** `POST /auth/login` define o cookie `dever_session` (`HttpOnly`). Tudo em `/admin/*` exige esse cookie.
Rotas `/public/*` são abertas (loja e acompanhamento do pedido pelo token).

## Sistema e login

| Método | Caminho | O que faz |
|---|---|---|
| GET | `/health` | Está no ar? |
| POST | `/auth/login` | `{email, password}`: entra |
| POST | `/auth/logout` | Sai |
| GET | `/auth/me` | Quem está logado |
| GET / PUT | `/admin/profile` | Dados da loja, Pix, entrega, vendedor (PUT aceita só os campos que mudaram) |

## Loja pública (sem login)

| Método | Caminho | O que faz |
|---|---|---|
| GET | `/public/store` | Dados públicos da loja (nome, WhatsApp, entrega, vendedor…) |
| GET | `/public/products?q=&category=&size=&sort=&limit=&page=` | Lista paginada (`limit` padrão 24, máx. 200; `page` começa em 1). `category` e `size` podem repetir; `sort` = `novos`, `menor`, `maior`. Devolve `total`, `page`, `pages`, `limit` além de `items`. Cada item traz `price_cents` (o que o cliente paga), `compare_at_cents` (preço riscado, ou nulo) e `discount_pct` |
| GET | `/public/products/{id}` | Produto com fotos, opções e relacionados |
| GET | `/public/cep/{cep}` | Consulta de CEP (`ok`, `notfound`, `unavailable`, `invalid`) |
| POST | `/public/cart/check` | `{lines:[{variant_id, qty}]}` devolve preço e estoque atuais |
| POST | `/public/checkout` | Cria o pedido: `{lines, customer:{name, phone, delivery, cep, street, number, neighborhood, complement, marketing_opt_in}}` → `{token, orders}`. `marketing_opt_in` (padrão `false`) é o aceite de promoções. Também guarda a mensagem de compra para o WhatsApp |
| GET | `/public/orders/{token}` | Acompanhamento completo (inclui QR e código Pix quando falta pagar e `marketing_opt_in`) |
| POST | `/public/orders/{token}/marketing` | `{opt_in: true/false}`: o cliente aceita ou recusa promoções pelo WhatsApp |
| GET | `/public/faq` | Perguntas frequentes ativas (as da loja ou as sugeridas) e dados de contato |
| GET | `/public/orders/{token}/state` | Versão leve para o site conferir mudanças a cada 30 s |
| POST | `/public/orders/{token}/paid` | Cliente avisa "já paguei" |
| POST | `/public/orders/{token}/return` | Cliente pede devolução (até 7 dias depois de entregue) |

## Catálogo (painel)

| Método | Caminho | O que faz |
|---|---|---|
| GET / POST | `/admin/product-types` | Tipos de produto |
| GET / POST | `/admin/products` | Lista (`q`, `status`, `low`, `limit`, `offset`; devolve `total`) / cria produto com opções |
| PATCH | `/admin/products/{id}` | Entre os campos: `compare_at_cents` (preço original riscado, precisa ser maior que `price_cents`) e `clear_compare_at: true` para tirar o desconto |
| GET / PATCH | `/admin/products/{id}` | Detalhe / edita |
| GET | `/admin/products/{id}/caption` | Legenda pronta para Instagram |
| POST | `/admin/products/{id}/variants` | Nova opção |
| PATCH | `/admin/variants/{id}` | Preço próprio, código de barras, ativar/desativar |
| POST | `/admin/products/{id}/photos` | Envia foto (multipart `file`, até 12 MB) |
| DELETE | `/admin/photos/{id}` | Apaga foto |
| POST | `/admin/photos/{id}/main` | Torna principal |

## Estoque (painel)

| Método | Caminho | O que faz |
|---|---|---|
| POST | `/admin/stock/receive` | Entrada de mercadoria (divide pela regra do canal) |
| POST | `/admin/stock/adjust` | Ajuste, contagem ou perda num canal |
| POST | `/admin/stock/reallocate` | Move peças entre balcão e online |
| GET | `/admin/stock/movements` | Livro-razão (`variant_id`, `product_id`, `limit`) |
| GET | `/admin/stock/sellable` | Opções com peça livre (alimenta a tela de venda) |
| GET | `/admin/stock/reconcile` | Confere saldo × movimentos |
| GET | `/admin/stock/allocation` | Regras de divisão por canal e exceções |
| PUT | `/admin/stock/allocation/{canal}` | Regra padrão (`apply_to_existing` redistribui o estoque atual) |
| PUT / DELETE | `/admin/stock/allocation/{canal}/variants/{id}` | Exceção por opção |
| POST | `/admin/sales/counter` | Venda no balcão |
| POST | `/admin/sales/counter/{movimento}/refund` | Devolve venda do balcão |

## Pedidos e entregas (painel)

| Método | Caminho | O que faz |
|---|---|---|
| GET | `/admin/orders?status=&limit=&offset=` | `abertos`, `aguardando_pagamento`, `entregue`, `encerrados`, `todos`. Devolve `total` e `counts` |
| GET | `/admin/customers?q=&segment=&sort=&limit=&offset=` | Clientes da loja online agrupados pelo WhatsApp (só pedidos pagos, sem cancelados/devolvidos). `segment` = `quente`, `morno`, `frio`; `sort` = `quentes`, `gasto`, `pedidos`, `recente`. Devolve `items`, `total`, `counts` e `summary` |
| GET | `/admin/customers/{whatsapp}/orders` | Pedidos pagos daquele cliente |
| GET | `/admin/customers/export.csv` | Mesma lista, em CSV, com os mesmos filtros |
| GET | `/admin/orders/{id}` | Detalhe com endereço, itens, histórico e lucro |
| POST | `/admin/orders/{id}/confirm-payment` | Confirma o Pix |
| POST | `/admin/orders/{id}/advance` | Próxima etapa (separando → saiu → entregue) |
| POST | `/admin/orders/{id}/cancel` | Cancela (ou aceita devolução, se já entregue) |
| POST | `/admin/orders/{id}/reject-return` | Recusa devolução |
| PUT | `/admin/orders/{id}/delivery` | Entregador, dia, período, recado |
| GET | `/admin/deliveries` | Quadro de entregas |

Estas rotas (e as de clientes, WhatsApp e demonstração) são **só da loja da plataforma**: a loja parceira recebe 403.

| Método | Caminho | O que faz |
|---|---|---|
| PUT | `/admin/orders/{id}/invoice` | `{number, key}`: a loja que vendeu informa a nota fiscal (chave de 44 números conferida). Vale também para parceira |
| POST | `/admin/orders/{id}/picked-up` | Marca as peças do pedido de parceira como retiradas |
| GET | `/admin/pickups` | Lista de retirada por loja parceira (sem dados do cliente) |

## Pagamento automático (Asaas)

| Método | Caminho | O que faz |
|---|---|---|
| POST | `/webhooks/asaas` | Aviso de pagamento do Asaas. Sem login; autenticado pelo cabeçalho `asaas-access-token`. Detalhes em [12-pagamento-asaas.md](12-pagamento-asaas.md) |

## Lojas parceiras (painel)

| Método | Caminho | Quem usa | O que faz |
|---|---|---|---|
| GET / POST | `/admin/partners` | plataforma | Lista com totais / cria a loja e devolve a senha provisória (uma vez) |
| GET / PATCH | `/admin/partners/{id}` | plataforma | Ficha / muda plano, mensalidade, porcentagens, pausa, "mostrar comprador" |
| POST | `/admin/partners/{id}/new-password` | plataforma | Gera nova senha provisória |
| GET | `/admin/partners/{id}/statement` | plataforma | Extrato da loja (linhas, totais, repasses) |
| POST | `/admin/partners/{id}/payout` | plataforma | `{reference}`: registra o repasse do que está liberado |
| GET | `/admin/statement` | parceira | O próprio extrato (a plataforma recebe 403) |
| PUT | `/auth/password` | todos | `{current, new}`: troca a própria senha (mínimo 8 caracteres) |

`GET /auth/me` passa a devolver `platform` (true na loja da plataforma) e o plano. Na vitrine pública, os produtos **não trazem
mais o campo `merchant`**, e peças de parceira sem estoque online não aparecem.

## WhatsApp, promoções e perguntas frequentes (painel)

| Método | Caminho | O que faz |
|---|---|---|
| GET | `/admin/whatsapp` | Visão geral: modo (`manual` ou `meta`), número de atendimento, contagens, texto do modelo da Meta. Nunca devolve o token |
| GET | `/admin/whatsapp/messages?kind=&status=&campaign_id=&limit=&offset=` | Mensagens (`compra` ou `promocao`; `pendente`, `enviada`, `falhou`, `ignorada`) |
| POST | `/admin/whatsapp/messages/{id}/status` | `{status}`: marca como `enviada`, `ignorada` ou volta para `pendente` (zera as tentativas) |
| POST | `/admin/whatsapp/send-now` | Tenta enviar agora as mensagens de compra pendentes (só no modo `meta`) |
| GET / POST | `/admin/whatsapp/contacts` | Lista quem aceitou promoções (`q`, `only_in`) / adiciona cliente do balcão (`{name, phone, confirmed:true}`) |
| POST | `/admin/whatsapp/contacts/{id}/optout` | Tira o cliente da lista (cancela mensagens pendentes dele) |
| GET / POST | `/admin/whatsapp/campaigns` | Lista campanhas / cria uma (`{title, body, segment}`; `segment` = `todos`, `quente`, `morno`, `frio`) e gera a lista de envio |
| DELETE | `/admin/whatsapp/campaigns/{id}` | Apaga campanha que ainda não enviou nada |
| GET / PUT | `/admin/faq` | Lê / grava as perguntas frequentes (`{items:[{question, answer, active}]}`, até 30; a gravação substitui tudo) |

`/admin/customers` passa a trazer `promo` (aceitou promoções) em cada cliente.

## Topo da loja (banner e carrossel)

| Método | Caminho | O que faz |
|---|---|---|
| GET | `/admin/hero` | Modo, tempo e imagens do topo |
| PUT | `/admin/profile` com `hero_mode` (`text`, `banner`, `carousel`) e `hero_interval` (3 a 20 segundos) | Escolhe como o topo aparece |
| POST | `/admin/hero/slides` (arquivo `file`) | Adiciona uma imagem (vira 1920 × 720; até 8) |
| PATCH | `/admin/hero/slides/{id}` | Título, texto, botão, link e ligar/desligar |
| POST | `/admin/hero/slides/{id}/image?kind=wide\|tall` | Troca a imagem larga ou envia a do celular (1080 × 1350) |
| DELETE | `/admin/hero/slides/{id}/mobile` | Remove só a imagem do celular |
| POST | `/admin/hero/slides/order` | Nova ordem (`ids` com todos os ids) |
| DELETE | `/admin/hero/slides/{id}` | Apaga a imagem e os arquivos |

A loja lê tudo em `GET /public/store`, no campo `hero`. Se o modo é banner ou carrossel mas não há imagem ligada, a API já devolve `mode: "text"`. Com carrossel e uma só imagem ligada, devolve `banner`. O link do botão só aceita `#âncora`, caminho da loja (`/p/3`) ou `https://`.

## Relatórios (painel)

| Método | Caminho | O que faz |
|---|---|---|
| GET | `/admin/dashboard?days=` | Números do painel |
| GET | `/admin/checklist` | Primeiros passos |
| GET | `/admin/sales?days=` | Histórico de vendas de todos os canais |
| GET | `/admin/export/stock.csv`, `/admin/export/sales.csv` | Planilhas (abrem direto no Excel) |
| GET | `/admin/reports/options` | Opções dos filtros (categorias, tipos, responsáveis, canais, ações) |
| GET | `/admin/reports/activity` | Ações em produtos (estoque + cadastro), com filtros e páginas. Devolve `items`, `total` e `summary` |
| GET | `/admin/reports/activity/export?format=xlsx\|csv` | O mesmo relatório em arquivo, com os mesmos filtros (até 50 mil linhas) |
| POST / DELETE | `/admin/demo` | Carrega / apaga produtos de exemplo |

Filtros de `/admin/reports/activity` e `/export` (todos opcionais): `date_from`, `date_to` (AAAA-MM-DD, horário de Brasília, inclusivos), `q` (nome, código ou SKU), `product_id`, `category`, `type_id`, `channel` (`store` ou `online`), `user_id` e `action` (repetível: `stock.sale`, `stock.purchase`, `catalog.updated`...). Sem `action`, o remanejamento automático entre canais fica de fora porque só polui a lista.

## Ainda não existe (planejado)

Chaves de API (`api_keys`) para PDV/ERP de outras lojas e webhook de pagamento do Asaas.
As tabelas já existem; falta a rota. Veja [07-proximos-passos.md](07-proximos-passos.md).

## Histórico de ações em produtos

O relatório junta duas fontes: `stock_movements` (entradas, vendas, ajustes, devoluções, remanejamentos) e `audit_log` com `entity = 'product'` (cadastro, alterações de preço, nome, custo, publicação, opções e fotos; o campo `changes` guarda o valor de antes e de depois). As duas só recebem linhas novas, nunca são editadas.
