# Banco de dados

Esquema multi-loja pensado para o plano: vender o **sistema de estoque** para comércios físicos e oferecer uma
**fatia do estoque deles** no nosso e-commerce. **34 tabelas, 7 módulos** (o sétimo, mensagens, guarda WhatsApp, aceite de promoções, campanhas e perguntas frequentes).

![Módulos](banco-de-dados/modulos.png)

Diagrama completo das tabelas: [banco-de-dados/er.png](banco-de-dados/er.png).
Scripts SQL prontos (gerados do próprio código, só para revisar): [SQL Server](banco-de-dados/schema_sqlserver.sql) e
[PostgreSQL](banco-de-dados/schema_postgresql.sql).

O módulo de estoque só conhece IDs de loja, lugar, SKU e canal. Ele não lê pedidos nem pagamentos.
É isso que permite tirá-lo do e-commerce no futuro sem reescrever nada.

## A ideia central: baldes por canal

O estoque de cada SKU é dividido em **baldes**, um por lugar e por canal (`stock_buckets`):

| Balde | Quem vende dele |
|---|---|
| `store` (balcão) | só a loja física |
| `online` (e-commerce) | só o nosso site |

Exemplo, regra "30% online" e entrada de 10 camisetas: 3 vão para o balde online e 7 para o balcão. O site só
enxerga 3. O balcão só mexe nos 7. **Nunca vendem a mesma peça.** Chegaram mais 5? Só as 5 novas são divididas.

Regras de divisão (`allocation_defaults` por loja e canal, `allocation_overrides` por SKU):

- `percent`: porcentagem das peças novas, em basis points (`3000` = 30%), arredondando para baixo;
- `fixed`: manter até N peças no canal;
- `all`: tudo vai para o canal (é o padrão da loja do dono hoje);
- `none`: nada vai para o canal;
- `safety_qty`: peças que nunca saem do balcão.

### Como o estoque se move

| Situação | O que acontece |
|---|---|
| Entrada de mercadoria | As peças novas são divididas pela regra do canal |
| Cliente cria pedido no site | `reserve`: segura a peça no balde online (não sai ainda) |
| Loja confirma o Pix | `commit`: a reserva vira saída definitiva |
| Pedido cancelado ou vencido | `release` / `expire`: a reserva é solta |
| Venda no balcão | Sai do balde do balcão. **Se faltar no balcão, o sistema puxa do online antes** (remanejamento registrado) |
| Devolução de venda do balcão | Volta para o balcão |
| Devolução de pedido do site | Volta para o balde online |
| Ajuste / contagem / perda | Mexe só no balde escolhido |
| "Mover entre canais" | Remanejamento manual (grava dois movimentos ligados por `group_id`) |

## Garantias que o próprio banco dá

- **Loja não mistura dados com outra loja.** Chaves estrangeiras compostas `(variant_id, merchant_id)` impedem
  que um estoque aponte para o SKU de outra loja, mesmo que o código erre.
- Estoque nunca negativo e nunca reservado acima do que existe (`CHECK`).
- SKU único por loja; número do pedido único por loja.
- A divisão de um pagamento tem que fechar: `bruto = comissão + líquido`.
- **Duas vendas ao mesmo tempo não vendem a última peça duas vezes.** A mudança é um `UPDATE` condicional atômico
  (testado em PostgreSQL com vários compradores disputando poucas peças: vendeu exatamente o que existia).
- O livro-razão `stock_movements` só recebe linhas. A conferência (`/admin/stock/reconcile`, tela **Estoque e canais**)
  confirma que o saldo de cada balde é igual à soma dos movimentos.
- Repetir o mesmo pedido da API (`idempotency_key`) não duplica o movimento.

## Preparado para o futuro

| Plano | Onde está pronto |
|---|---|
| Vender o sistema de estoque a outras lojas | `merchants`, `memberships`, `locations`, `api_keys` e `merchant_id` em tudo |
| Várias lojas físicas ou depósitos por comerciante | `locations`, estoque por lugar |
| Fatia do estoque no nosso e-commerce | baldes por canal e regras de alocação |
| Carrinho com peças de lojas diferentes | `checkouts` (compra do cliente) vira um `orders` por loja |
| Comissão da plataforma e repasse | `merchant_channels.commission_bps`, `payment_splits`, `payouts` |
| Pix manual hoje, Asaas amanhã | `payments.provider` |
| Separar o estoque em outro sistema | `outbox_events` (avisos `stock.changed`, `stock.sold`…) gravados na mesma transação |
| PDV ou ERP do comerciante falando com a API | `api_keys` (só o hash fica guardado) |
| Novos canais (Mercado Livre, site próprio) | nova linha em `channels`, novo balde, mesma lógica |

## Lojas parceiras: colunas e regras

Veja o fluxo completo em [11-lojas-parceiras.md](11-lojas-parceiras.md). O que mudou no banco (migração `0006`):

| Tabela | Coluna | Para quê |
|---|---|---|
| `merchants` | `plan` (`own`, `subscription`, `commission`) | Tipo de contrato; a loja da plataforma é `own` |
| `merchants` | `monthly_fee_cents`, `billing_status` (`trial`, `ok`, `overdue`) | Mensalidade e situação da cobrança (só registro; a cobrança ainda é manual) |
| `merchants` | `share_buyer_for_invoice` | Se a loja parceira pode ver o nome do comprador para a nota fiscal (padrão: não) |
| `orders` | `invoice_number`, `invoice_key`, `invoice_at` | Nota fiscal informada pela loja que vendeu |
| `orders` | `picked_up_at` | Quando as peças foram retiradas na loja parceira |

Os valores de `plan` e `billing_status` são validados pela API, sem `CHECK` no banco (o SQLite não consegue recriar a tabela
`merchants` com as chaves estrangeiras ligadas). O número do pedido é **global** (um só contador para todas as lojas), para o cliente nunca ver
sequências diferentes. O repasse usa `payment_splits` (`pending` → `available` → `paid_out`, ou `refunded`) e `payouts`.

## Escolher o banco: SQL Server, PostgreSQL ou SQLite

O banco é escolhido pela variável `DATABASE_URL` (arquivo `.env` na pasta principal do projeto).
O `iniciar.bat` cria o `.env` na primeira vez, já com SQLite (teste rápido, sem instalar nada).

### SQL Server no seu computador

1. Tenha o **ODBC Driver 18 for SQL Server** instalado (baixe no site da Microsoft: "Download ODBC Driver for SQL Server").
2. Crie um banco **vazio** chamado `dever` (no SQL Server Management Studio: botão direito em *Databases* → *New Database*).
3. No `.env`, deixe só esta linha sem `#` (e comente a do SQLite):
   ```
   DATABASE_URL=mssql+pyodbc://@localhost/dever?driver=ODBC+Driver+18+for+SQL+Server&trusted_connection=yes&TrustServerCertificate=yes
   ```
   Se o seu SQL Server tem nome de instância (ex.: `localhost\SQLEXPRESS`), troque `localhost` por `localhost\SQLEXPRESS`
   (na URL, a barra invertida pode ser escrita como `%5C`).
4. Rode `iniciar.bat`. Ele cria as tabelas sozinho (`alembic upgrade head`) e pede seu e-mail e senha do painel.
5. Para trazer os dados antigos: feche as janelas pretas e rode `importar-dados-antigos.bat`.

> **Atenção:** o suporte a SQL Server foi escrito e o script SQL é gerado pelo código, mas **nunca foi executado
> contra um SQL Server de verdade** (o ambiente onde o sistema foi construído não tinha um). Seu computador será o
> primeiro teste. Se aparecer erro, envie a mensagem completa. Veja [08-limites-conhecidos.md](08-limites-conhecidos.md).

### Azure SQL

Mesmo formato, com usuário e senha:
`mssql+pyodbc://USUARIO:SENHA@SERVIDOR.database.windows.net/dever?driver=ODBC+Driver+18+for+SQL+Server`
Detalhes em [04-publicar-no-azure.md](04-publicar-no-azure.md). Se a senha tiver caracteres especiais (`@`, `:`, `/`, `#`),
codifique-os (`@` vira `%40`).

### PostgreSQL (mais barato no Azure)

`DATABASE_URL=postgresql+psycopg://USUARIO:SENHA@SERVIDOR/dever`. Os testes automáticos rodam em PostgreSQL
(inclusive o de concorrência), então esse caminho está validado. Para migrar de SQL Server para PostgreSQL com dados:
crie o banco novo, rode `python -m dever_api.cli migrate` e copie as tabelas (veja a tarefa em
[07-proximos-passos.md](07-proximos-passos.md)).

## Portabilidade: o que foi evitado de propósito

- texto sempre Unicode (`NVARCHAR` no SQL Server) e dinheiro em centavos inteiros;
- datas em UTC (`DATETIME2` no SQL Server);
- nenhum `UNIQUE` em coluna que aceita `NULL` (SQL Server trata `NULL` como valor igual) e nenhum `ON DELETE CASCADE`
  (SQL Server limita caminhos em cascata);
- JSON guardado como texto.

## Mudar o banco depois (migrações)

Toda mudança de tabela vira um arquivo em `backend/migrations/versions/`. Nunca altere tabelas à mão em produção.
Veja [09-desenvolvimento.md](09-desenvolvimento.md).
