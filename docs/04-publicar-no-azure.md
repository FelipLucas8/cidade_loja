# Publicar no Azure (a parte que você faz)

> **Só quer testar o Pix automático (Asaas) com uma URL https?** Use o guia mais curto [13-azure-teste-pix.md](13-azure-teste-pix.md) (plano grátis F1 e banco SQLite). Este aqui é o caminho completo, com Azure SQL.

Este guia leva o site para a internet com **custo zero para demonstrar** e diz quando passar para um plano pago.
Eu não tenho acesso à sua conta Azure, então estes passos são seus. Nada aqui foi testado numa conta real
(veja [08-limites-conhecidos.md](08-limites-conhecidos.md)). Se algum passo falhar, copie a mensagem de erro e me envie.

> **Limites mudam.** Os números abaixo são os que a Microsoft publicava quando o guia foi escrito. Confira no portal
> e nas páginas oficiais antes de criar: [App Service pricing](https://azure.microsoft.com/pricing/details/app-service/linux/),
> [Azure SQL Database free offer](https://learn.microsoft.com/azure/azure-sql/database/free-offer).

## O que vai existir no Azure

```
Internet ─► App Service "dever-loja"  (Node.js, o site)  ─► /api, /media ─► App Service "dever-api" (Python)
                                                                                    │
                                                                         Azure SQL Database (banco)
                                                                         + pasta /home/data/fotos (fotos)
```

| Peça | Plano de demonstração | Observação |
|---|---|---|
| Site (`frontend`) | App Service Linux **F1 (grátis)** | Dorme sem visitas; limite diário de CPU (cerca de 60 min); 1 GB de memória e disco; sem garantia; **sem domínio próprio** |
| API (`backend`) | App Service Linux **F1 (grátis)** | Mesmos limites |
| Banco | **Azure SQL Database, oferta gratuita** | Tem limite mensal de uso (cerca de 100 mil vCore-segundos e 32 GB) e pausa sozinho quando fica sem uso; o primeiro acesso depois da pausa demora |
| Fotos | Disco do App Service (`/home/data/fotos`) | 1 GB. Depois: Blob Storage |

**Primeira venda real?** Passe os dois App Services para **B1** (pago, pequeno), que tem "Always On", domínio próprio e HTTPS
próprio. Com o banco ainda na oferta gratuita ou num plano pago pequeno. Veja o custo atual na calculadora de preços da Azure.

## Antes de começar

1. Conta Azure (https://azure.microsoft.com/free). Ela pede cartão para confirmar identidade.
2. **Crie um alerta de gasto**: portal → *Cost Management* → *Budgets* → crie um orçamento mensal (ex.: R$ 30) com aviso por e-mail.
3. Tenha o projeto funcionando no seu computador (`iniciar.bat`) para ter certeza de que o código está bom.
4. Escolha nomes (precisam ser únicos no mundo): por exemplo `dever-api-felipe` e `dever-loja-felipe`.
   Os endereços ficam `https://dever-api-felipe.azurewebsites.net` e `https://dever-loja-felipe.azurewebsites.net`.

## Passo 1: grupo de recursos

Portal → *Resource groups* → *Create* → nome `rg-dever`, região **Brazil South** (ou a mais próxima que tenha a oferta gratuita do SQL).

## Passo 2: banco Azure SQL (gratuito)

1. Portal → *Create a resource* → *SQL Database*.
2. Grupo `rg-dever`, nome do banco `dever`.
3. Em *Server*: *Create new* → autenticação **SQL** (anote usuário e senha em um gerenciador de senhas; **nunca** em arquivo do projeto).
4. Na tela de criação, procure *"Want to try Azure SQL Database for free?"* → **Apply offer**. Quando a conta não oferecer, escolha o menor nível (Basic/Serverless) e fique de olho no custo.
5. Em *Networking*: marque **Allow Azure services and resources to access this server** (para a API conectar) e **Add current client IP address** (para você conectar do seu computador, se quiser).
6. Crie. Depois monte a URL de conexão (troque os valores; se a senha tiver caractere especial, codifique: `@` vira `%40`, `#` vira `%23`):

```
mssql+pyodbc://USUARIO:SENHA@SERVIDOR.database.windows.net/dever?driver=ODBC+Driver+18+for+SQL+Server
```

## Passo 3: App Service da API

1. *Create a resource* → *Web App*.
2. Grupo `rg-dever`, nome `dever-api-felipe`, **Publish: Code**, **Runtime stack: Python 3.12** (ou a versão LTS mais nova disponível), **Operating System: Linux**, região a mesma.
3. *Pricing plan*: **Free F1**. Crie.
4. Abra o app → *Settings → Environment variables → App settings* e adicione:

| Nome | Valor |
|---|---|
| `DATABASE_URL` | a URL do Passo 2 |
| `SESSION_SECRET` | uma chave longa e aleatória (veja abaixo como gerar) |
| `COOKIE_SECURE` | `1` |
| `MEDIA_DIR` | `/home/data/fotos` |
| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` |
| `WEBSITES_PORT` | `8000` |

Gerar a chave (no seu computador): `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

5. *Settings → Configuration → General settings → Startup Command*: `bash startup.sh` e salve.
   Esse script instala o driver ODBC do SQL Server, cria/atualiza as tabelas e liga a API (arquivo `infra/azure/startup.sh`).

> A API **se recusa a iniciar** com `COOKIE_SECURE=1` e a chave de sessão padrão. Isso é de propósito.

## Passo 4: App Service do site

1. *Create a resource* → *Web App*: nome `dever-loja-felipe`, **Runtime stack: Node 22 LTS** (ou a LTS mais nova), Linux, **Free F1**.
2. App settings:

| Nome | Valor |
|---|---|
| `API_URL` | `https://dever-api-felipe.azurewebsites.net` |
| `HOSTNAME` | `0.0.0.0` |

3. *General settings → Startup Command*: `node server.js`.

> **Importante:** o Next.js "grava" o endereço da API dentro do site na hora de **construir** (`npm run build`). O mesmo `API_URL`
> precisa estar definido **na construção** (Passo 5). Mudou o endereço da API? Construa e publique o site de novo.

## Passo 5: publicar o código

### Opção A: GitHub Actions (recomendado)

1. Coloque o projeto num repositório **privado** do GitHub (o `.gitignore` já impede subir `.env`, `dados/` e senhas).
2. No portal, em cada App Service: *Overview → Get publish profile* (baixa um arquivo). Abra o arquivo, copie **todo o conteúdo**.
3. No GitHub: *Settings → Secrets and variables → Actions*:
   - Segredos: `AZURE_API_PUBLISH_PROFILE` e `AZURE_LOJA_PUBLISH_PROFILE` (o conteúdo de cada arquivo).
   - Variáveis: `AZURE_API_APP` = `dever-api-felipe`, `AZURE_LOJA_APP` = `dever-loja-felipe`, `API_URL` = `https://dever-api-felipe.azurewebsites.net`.
4. Aba *Actions* → **Publicar no Azure** → *Run workflow*. Ele roda os testes, publica a API e depois o site (`.github/workflows/publicar-azure.yml`).

### Opção B: pelo seu computador (sem GitHub)

Instale a [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) e entre com `az login`. No PowerShell, na pasta do projeto:

```powershell
# API
Remove-Item -Recurse -Force pacote-api -ErrorAction SilentlyContinue
New-Item -ItemType Directory pacote-api | Out-Null
Copy-Item -Recurse backend\dever_api, backend\migrations -Destination pacote-api
Copy-Item backend\alembic.ini, backend\requirements.txt, infra\azure\startup.sh -Destination pacote-api
Compress-Archive -Path pacote-api\* -DestinationPath api.zip -Force
az webapp deploy --resource-group rg-dever --name dever-api-felipe --src-path api.zip --type zip

# Site
cd frontend
$env:API_URL = "https://dever-api-felipe.azurewebsites.net"
npm ci
npm run build
Copy-Item -Recurse .next\static .next\standalone\.next\static
Copy-Item -Recurse public .next\standalone\public
Compress-Archive -Path .next\standalone\* -DestinationPath ..\loja.zip -Force
cd ..
az webapp deploy --resource-group rg-dever --name dever-loja-felipe --src-path loja.zip --type zip
```

## Passo 6: criar seu acesso ao painel

No portal, abra o App Service da API → *Development Tools → SSH* (ou *Console*). Dentro dele:

```bash
cd /home/site/wwwroot
source antenv/bin/activate        # ambiente Python criado pela publicação (se existir)
DEVER_ADMIN_PASSWORD='uma-senha-forte' python -m dever_api.cli init --email voce@email.com --name "Felipe" --store "Dever"
```

(`startup.sh` já criou as tabelas.) Depois entre em `https://dever-loja-felipe.azurewebsites.net/admin`.
O primeiro acesso demora (o plano grátis acorda devagar e o banco gratuito sai da pausa).

## Passo 7: levar os dados antigos para o Azure (uma vez)

O jeito mais simples é importar **do seu computador** direto no banco do Azure e depois enviar as fotos:

1. No Azure SQL, em *Networking*, confirme que o IP do seu computador está liberado.
2. Num terminal na pasta `backend` (troque os valores). **Use a janela só durante a importação; não salve a senha em arquivo:**
   ```
   ..\.venv\Scripts\activate
   set DATABASE_URL=mssql+pyodbc://USUARIO:SENHA@SERVIDOR.database.windows.net/dever?driver=ODBC+Driver+18+for+SQL+Server
   set MEDIA_DIR=%CD%\..\dados\fotos-azure
   python -m dever_api.cli migrate
   python -m dever_api.cli init --email voce@email.com --name "Felipe" --store "Dever"
   python -m dever_api.cli import-legacy --data "C:\Users\felip\Dever\dever-estoque\data"
   ```
   (Se já criou o acesso no Passo 6, pule o `init`.)
3. Envie a pasta `dados\fotos-azure` para `/home/data/fotos` do App Service (compacte em `fotos.zip` e use o Kudu: `https://dever-api-felipe.scm.azurewebsites.net/newui` → *File Manager* → arraste o zip para a pasta `data/fotos` e extraia).
   Confirme: o endereço `https://dever-loja-felipe.azurewebsites.net/media/<nome-de-uma-foto>` abre a imagem.

## Passo 8: conferir antes de divulgar

- [ ] `https://dever-loja-felipe.azurewebsites.net` abre a vitrine com os produtos e fotos.
- [ ] Faça um pedido de teste até o fim e **pague R$ 1,00 de verdade** no Pix para conferir chave e valor; depois cancele o pedido no painel.
- [ ] Painel funciona (login, confirmar pagamento, avançar etapas).
- [ ] Configurações → "Quem vende" preenchido; textos legais revisados.
- [ ] `https://dever-api-felipe.azurewebsites.net/api/v1/docs` **não** abre (docs desligados com `COOKIE_SECURE=1`).
- [ ] Orçamento/alerta de gasto criado.

## Domínio próprio e HTTPS

O plano grátis não aceita domínio próprio (confirme no portal). Com o plano **B1** ou superior: *Custom domains → Add custom domain*,
crie o registro DNS que o portal mostrar e peça o **certificado gerenciado** gratuito. Atualize "Endereço da loja na internet" em Configurações.

## Se algo der errado

| Sintoma | Onde olhar |
|---|---|
| Site mostra "fora do ar por um instante" | API parada ou lenta acordando. Abra `https://dever-api-felipe.azurewebsites.net/api/v1/health` |
| API não sobe | App Service → *Log stream*. Erros comuns: `DATABASE_URL` errada, firewall do SQL, driver ODBC (veja a saída do `startup.sh`), `SESSION_SECRET` ausente |
| Erro 503 logo depois de publicar | A instalação do driver e a criação de tabelas levam alguns minutos na primeira vez |
| Login funciona e depois "cai" | `COOKIE_SECURE=1` exige HTTPS: use o endereço `https://` |
| Fotos quebradas | `MEDIA_DIR` e a pasta `/home/data/fotos` precisam coincidir |
| Passou da cota diária (plano grátis) | O app para até o dia seguinte. Passe para B1 |

## Voltar atrás

- **Código ruim publicado:** publique de novo a versão anterior (Actions → escolha o commit anterior) ou use *Deployment Center → Logs* para ver o histórico.
- **Banco:** use a restauração pontual do Azure SQL (*Restore*) para criar uma cópia do banco de um momento anterior.

## Depois (quando migrar para PostgreSQL)

Crie um *Azure Database for PostgreSQL Flexible Server* menor, troque `DATABASE_URL` por
`postgresql+psycopg://USUARIO:SENHA@SERVIDOR.postgres.database.azure.com/dever`, rode `migrate` e copie os dados.
O `startup.sh` só instala o driver ODBC quando a URL começa com `mssql`.
