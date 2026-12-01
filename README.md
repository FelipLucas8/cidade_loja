# Dever: loja online + sistema de estoque

Loja virtual e painel de estoque para comércios locais (começando por roupas). O estoque de cada peça é dividido
entre o **balcão** da loja física e a **loja online**, para as duas vendas nunca disputarem a mesma peça.

## Rodar no seu computador (Windows)

1. Instale **Python 3.12+** (marque *Add python.exe to PATH*) e **Node.js LTS**.
2. Dê dois cliques em **`iniciar.bat`**. Na primeira vez ele instala o que falta e pergunta e-mail e senha do painel.
3. Abra `http://localhost:3000/admin` (painel) e `http://localhost:3000` (loja).
4. Para trazer os dados do sistema antigo: **`importar-dados-antigos.bat`**.

## Onde está cada coisa

| Pasta | O que tem |
|---|---|
| `docs/` | **Toda a documentação** (comece por `docs/README.md`) e as tarefas futuras (`docs/07-proximos-passos.md`) |
| `backend/` | API em Python (FastAPI), regras de estoque e pedidos, banco, testes |
| `frontend/` | Loja e painel em Next.js (TypeScript) |
| `infra/azure/` | Arquivos para publicar no Azure |
| `.github/workflows/` | Publicação manual no Azure pelo GitHub |

## Em uma frase

Navegador → site (Next.js) → `/api` → API (FastAPI) → SQL Server (agora) ou PostgreSQL (depois).
Detalhes em [`docs/02-arquitetura.md`](docs/02-arquitetura.md).

## Importante

- **Segredos**: o arquivo `.env` (chave de sessão, URL do banco) é só seu. Ele está no `.gitignore`.
- **Limites conhecidos** (SQL Server e Azure ainda não testados, Pix manual): [`docs/08-limites-conhecidos.md`](docs/08-limites-conhecidos.md).
