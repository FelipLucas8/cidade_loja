# Teste do Pix automático no Azure (plano grátis F1)

Objetivo: colocar o sistema numa **URL https pública** só para o Asaas conseguir avisar o pagamento (webhook). É um ambiente de **teste**, não de venda.
Para vender de verdade, use o guia completo em [04-publicar-no-azure.md](04-publicar-no-azure.md) (banco Azure SQL, plano pago pequeno).

> Eu não tenho acesso à sua conta Azure. Os arquivos foram testados simulando o que o Azure faz (pacote, `startup.sh`, site e API juntos), mas **nunca numa conta Azure real**. Se algum passo do portal estiver diferente, a tela do Azure muda de tempos em tempos: siga o nome do campo, não a posição.

## O que vai existir

```
Cliente / Asaas ─► https://cidade-loja-SUFIXO.azurewebsites.net      (site, Node)  ─► /api, /media ─►  https://cidade-loja-api-SUFIXO.azurewebsites.net (API, Python)
                                                                                                         banco SQLite em /home/data/dever.db
```

- **Dois App Services F1** (um para o site, outro para a API). O plano F1 é grátis, mas: dorme sem visitas (primeira resposta demora), cerca de 60 minutos de CPU por dia, 1 GB de memória e disco, **sem "Always On"**, sem domínio próprio (o `*.azurewebsites.net` já vem com https).
- **Banco SQLite** dentro de `/home/data` (a pasta que o Azure mantém entre reinícios). Serve para teste. **Não use para vender**: é um arquivo único num disco de rede, aguenta pouca gente ao mesmo tempo e some se você apagar o app.
- A URL do webhook que você dá ao Asaas é a da **API**: `https://cidade-loja-api-SUFIXO.azurewebsites.net/api/v1/webhooks/asaas` (também funciona pelo site, pois ele repassa `/api`).

Escolha um `SUFIXO` só seu (por exemplo `felipe`). Os nomes `*.azurewebsites.net` são únicos no mundo todo; se o nome já existir, mude o sufixo.

## Passo 1: GitHub

O código vai para `https://github.com/FelipLucas8/cidade_loja` (repositório **privado**). O arquivo `.gitignore` já impede subir `.env`, `dados/` e senhas.

## Passo 2: criar os dois App Services (no portal do Azure)

1. Conta Azure em https://azure.microsoft.com/free (pede cartão só para confirmar identidade).
2. *Create a resource* → **Web App**, **duas vezes**. Em comum: grupo de recursos novo `rg-cidade-loja`, **Publish: Code**, **Operating System: Linux**, região **Brazil South** (ou a mais próxima que ofereça o F1), **Pricing plan: Free F1**.
   - API: nome `cidade-loja-api-SUFIXO`, **Runtime stack: Python 3.12**.
   - Site: nome `cidade-loja-SUFIXO`, **Runtime stack: Node 22 LTS**.
   Se o portal não deixar criar o segundo plano F1, escolha o mesmo plano grátis já criado.
3. Em **cada** app: *Settings → Configuration → General settings* → ligue **SCM Basic Auth Publishing Credentials** e salve (contas novas vêm desligadas; sem isso o GitHub não consegue publicar).

## Passo 3: configurar a API

App `cidade-loja-api-SUFIXO` → *Settings → Environment variables → App settings*. Adicione (valores entre `<>` são seus):

| Nome | Valor |
|---|---|
| `DATABASE_URL` | `sqlite:////home/data/dever.db` (quatro barras) |
| `MEDIA_DIR` | `/home/data/fotos` |
| `SESSION_SECRET` | chave longa e aleatória: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `COOKIE_SECURE` | `1` |
| `WEBSITES_PORT` | `8000` |
| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` |
| `ASAAS_ENV` | `sandbox` |
| `ASAAS_API_KEY` | `<chave de API do sandbox>` |
| `ASAAS_PIX_KEY` | `<chave Pix cadastrada no Asaas; de preferência uma chave aleatória, não o CPF>` |
| `ASAAS_WEBHOOK_TOKEN` | `<senha de 32+ caracteres que você inventa>` (a mesma vai no Asaas, passo 6) |
| `DEVER_ADMIN_EMAIL` | `<seu e-mail do painel>` |
| `DEVER_ADMIN_PASSWORD` | `<senha forte do painel, 8+ caracteres>` |
| `DEVER_STORE_NAME` | `Cidade Loja` |

Digite esses valores **só no portal**. Não coloque no GitHub, no chat nem em arquivo do projeto.

Depois, *Settings → Configuration → General settings → Startup Command*: `bash startup.sh` e salve.

O `startup.sh` (em `infra/azure/`) cria a pasta do banco, atualiza as tabelas, cria a loja e o dono (só na primeira vez) e liga a API.
Depois de entrar no painel uma vez, **apague `DEVER_ADMIN_PASSWORD`** das configurações.

## Passo 4: configurar o site

App `cidade-loja-SUFIXO` → App settings:

| Nome | Valor |
|---|---|
| `API_URL` | `https://cidade-loja-api-SUFIXO.azurewebsites.net` |
| `HOSTNAME` | `0.0.0.0` |

*General settings → Startup Command*: `node server.js`.

> O Next.js "grava" o endereço da API dentro do site na hora de **construir**. O mesmo `API_URL` precisa estar nas variáveis do GitHub (passo 5). Trocou o endereço da API? Rode a publicação de novo.

## Passo 5: publicar pelo GitHub Actions

1. No portal, em cada app: *Overview → Download publish profile* (baixa um arquivo). Abra e copie **todo o conteúdo**.
2. No GitHub, repositório `cidade_loja` → *Settings → Secrets and variables → Actions*:
   - Em **Secrets**: `AZURE_API_PUBLISH_PROFILE` e `AZURE_LOJA_PUBLISH_PROFILE` (o conteúdo de cada arquivo).
   - Em **Variables**: `AZURE_API_APP` = `cidade-loja-api-SUFIXO`, `AZURE_LOJA_APP` = `cidade-loja-SUFIXO`, `API_URL` = `https://cidade-loja-api-SUFIXO.azurewebsites.net`.
3. Aba **Actions** → *Publicar no Azure* → **Run workflow**. Ele roda os testes, publica a API, confere `/api/v1/health` (até 5 minutos) e publica o site.
4. Abra `https://cidade-loja-api-SUFIXO.azurewebsites.net/api/v1/health`: deve mostrar `{"ok":true}`. Abra o site e entre em `/admin` com o e-mail e a senha do passo 3.

Sem GitHub Actions: o passo "Opção B" de [04-publicar-no-azure.md](04-publicar-no-azure.md) publica pelo seu computador com a Azure CLI.

## Passo 6: ligar o webhook no Asaas (sandbox)

No Asaas sandbox: *Integrações → Webhooks → Criar*, tipo **cobranças**:

- URL: `https://cidade-loja-api-SUFIXO.azurewebsites.net/api/v1/webhooks/asaas`
- Token de autenticação: o mesmo valor de `ASAAS_WEBHOOK_TOKEN`
- Eventos: **PAYMENT_RECEIVED** (e PAYMENT_CONFIRMED, se quiser)
- Envio: sequencial

## Passo 7: a compra de teste

1. **Acorde o site** abrindo a página inicial (o F1 dorme). Cadastre um produto no painel (ou, no *SSH* do app da API: `cd /home/site/wwwroot && python -m dever_api.cli demo`).
2. Compre um item pelo site. Na tela do pedido, o QR Code do Asaas aparece.
3. No Asaas, use *Testar pagamento de QRCodes Pix* (sandbox) para "pagar" aquele QR Code.
4. Em até alguns segundos a tela do pedido (ela consulta a cada 5 segundos) muda para **Pagamento confirmado**, e no painel o pedido aparece como pago.

## Se algo der errado

| Sintoma | O que olhar |
|---|---|
| Deploy falha com erro de autenticação | Passo 2.3 (SCM Basic Auth) e se o publish profile foi copiado inteiro |
| `/health` não responde | Portal → app da API → *Log stream*. Veja se `startup.sh` está no Startup Command e se `SESSION_SECRET` foi preenchido (com `COOKIE_SECURE=1` a API se recusa a iniciar com a chave padrão) |
| Site abre mas o painel dá erro de rede | `API_URL` do site errado ou construído com outro valor: corrija a variável do GitHub e publique de novo |
| Webhook devolve 401 | Token do Asaas diferente de `ASAAS_WEBHOOK_TOKEN` |
| Webhook devolve 503 | `ASAAS_WEBHOOK_TOKEN` não está nas configurações da API |
| O QR Code não aparece (volta para Pix manual) | `ASAAS_API_KEY` ou `ASAAS_PIX_KEY` errados ou de outro ambiente. Teste com `python -m dever_api.cli asaas-test` no SSH da API |
| Pagou e o pedido não confirmou | Log stream da API (procure `webhooks/asaas`); no Asaas, veja se o webhook não ficou **pausado** (o Asaas pausa a fila depois de muitos erros) |
| Primeira resposta lenta (30 s ou mais) | Normal no F1 depois de ficar parado. O Asaas tenta de novo se o aviso demorar |
| "Quota exceeded" no portal | Acabaram os ~60 minutos de CPU do dia. O app volta no dia seguinte (ou passe para B1) |

## Limites deste teste (sem enfeite)

- **Nunca rodou numa conta Azure real.** Só foi simulado fora dela.
- SQLite num disco de rede: bom para um comprador por vez. Para vender, use Azure SQL ou PostgreSQL.
- O F1 pode atrasar o webhook ao acordar. Por isso o Asaas reenvia e o sistema não confirma o mesmo pagamento duas vezes.
- Sem backup automático. Os dados do teste podem ser apagados sem aviso.
- Terminou o teste? Apague o grupo de recursos `rg-cidade-loja` no portal para não deixar nada ligado, e **apague o webhook** do Asaas ou troque o endereço.
