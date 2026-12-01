# Arquitetura

## Visão geral

```
Navegador do cliente / do dono
        │  (só fala com o site, mesma origem: cookies simples e seguros)
        ▼
┌──────────────────────────┐        ┌───────────────────────────┐
│ frontend/  (Next.js)     │ /api ► │ backend/  (FastAPI)       │
│ loja + painel            │ /media │ regras de negócio         │
│ páginas em TypeScript    │ ◄──────│ módulos independentes     │
└──────────────────────────┘        └─────────────┬─────────────┘
                                                  │ SQLAlchemy
                                                  ▼
                                    SQL Server (agora) ou PostgreSQL (depois)
```

- O navegador **só conversa com o site**. O Next.js repassa `/api/*` e `/media/*` para a API
  (`rewrites` em `frontend/next.config.mjs`). Por isso o cookie de login é da mesma origem e não precisa de CORS.
- As páginas da loja são renderizadas no servidor (bom para Google e para compartilhar link no WhatsApp).
  A sacola, o checkout e o painel rodam no navegador.

## Pastas

```
dever-plataforma/
  iniciar.bat                  liga tudo no seu computador
  importar-dados-antigos.bat   traz os dados do sistema antigo
  docs/                        esta documentação
  infra/azure/                 arquivos para publicar no Azure
  backend/
    dever_api/
      main.py                  cria o app, rotas em /api/v1, tarefa de expirar reservas
      cli.py                   comandos: prepare, migrate, init, set-password, jobs, demo, import-legacy
      core/                    configuração, banco, segurança, validações, fuso horário
      lib/                     Pix (BR Code + QR), CEP, fotos
      modules/                 <- um módulo por assunto
        merchants/             lojas, usuários, login, perfil da loja, canais
        catalog/               produtos, opções, fotos, tipos, vitrine pública
        inventory/             ESTOQUE (baldes, reservas, regras, livro-razão)
        orders/                checkout, pedidos, entrega, devolução
        payments/              pagamentos, divisão por loja, repasse
        system/                eventos de saída (outbox) e auditoria
        reports/               painel, vendas, exportações CSV
    migrations/                Alembic: versões do banco
    tests/                     testes automáticos
  frontend/
    src/app/(loja)/            páginas da loja
    src/app/(admin)/admin/     páginas do painel
    src/components/            peças reutilizáveis
    src/lib/                   formatação, máscaras, sacola, chamadas à API
    src/styles/                shop.css (loja), admin.css (painel)
```

Cada módulo do backend tem `models.py` (tabelas), `service.py` (regras), `schemas.py` (formato dos dados) e
`router.py` (endereços). **Regra de ouro:** o módulo `inventory` só conhece IDs (loja, lugar, opção, canal).
Ele não lê pedidos nem pagamentos. Isso permite tirá-lo do e-commerce no futuro e vendê-lo como sistema separado.

## Decisões e motivos

| Decisão | Motivo |
|---|---|
| API separada do site | Mais tarde o PDV/ERP de outras lojas conversam com a mesma API; o site é só mais um cliente |
| Monólito modular (um programa, vários módulos) | Simples de publicar e barato; os módulos já estão separados para dividir depois |
| FastAPI + SQLAlchemy + Alembic | Código claro, testável, banco trocável por uma variável (`DATABASE_URL`) |
| Dinheiro em centavos inteiros | Evita erro de arredondamento |
| Datas em UTC, tela em horário de Brasília | Evita bagunça de fuso e horário de verão |
| Texto sempre Unicode | Acentos corretos em qualquer banco |
| Sem `ON DELETE CASCADE`, sem `UNIQUE` em coluna que aceita vazio | Funcionam igual em SQL Server e PostgreSQL |
| Sessão por cookie assinado, senha com scrypt | Sem biblioteca externa de login; cookie `HttpOnly` |
| Pix manual (BR Code próprio) | Não exige CNPJ nem provedor. Troca por Asaas depois (`payments.provider`) |
| Carrinho no navegador | Sem cadastro do cliente; preço e estoque sempre vêm da API |

## Segurança já implementada

- Senhas com scrypt; cookie de sessão assinado, `HttpOnly`, `SameSite=Lax` e `Secure` quando `COOKIE_SECURE=1`.
- Limite de tentativas de login (conta/IP).
- A API **recusa iniciar** em modo seguro (`COOKIE_SECURE=1`) com a chave de sessão padrão.
- Documentação interativa da API (`/api/v1/docs`) fica desligada quando `COOKIE_SECURE=1`.
- Uma loja nunca enxerga dados de outra: chaves estrangeiras compostas no banco e filtro `merchant_id` em toda consulta.
- Link do pedido usa um token aleatório longo (não dá para adivinhar o número do vizinho).
- Todo valor vem do servidor: o navegador só diz **qual opção e quantas**; preço e estoque são recalculados na API.
