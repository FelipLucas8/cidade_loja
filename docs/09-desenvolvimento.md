# Desenvolvimento

## Rodar em modo desenvolvedor

```
# API
cd backend
pip install -r requirements-dev.txt
python -m dever_api.cli prepare      # cria .env, tabelas e usuário
python -m uvicorn dever_api.main:app --reload --port 8000

# Site (outro terminal)
cd frontend
npm install
npm run dev                          # http://localhost:3000
```

O site usa `API_URL` (padrão `http://127.0.0.1:8000`) para falar com a API.

## Testes

```
cd backend
python -m pytest                     # roda em SQLite
```

Para rodar também no PostgreSQL (inclui o teste de concorrência), aponte `TEST_DATABASE_URL` para um banco **descartável**
(os testes criam e apagam tabelas):
`TEST_DATABASE_URL=postgresql+psycopg://usuario:senha@localhost:5432/dever_teste python -m pytest`.
Veja `tests/conftest.py`.

Site: `npm run typecheck` e `npm run build` precisam passar.

## Criar uma mudança no banco (migração)

1. Edite o `models.py` do módulo.
2. `cd backend && python -m alembic revision --autogenerate -m "o que mudou"`.
3. **Leia o arquivo gerado** em `migrations/versions/` e confira (autogerar erra em alguns casos).
4. `python -m alembic upgrade head` e rode os testes.
5. Regenere os scripts em `docs/banco-de-dados/`:
   ```
   set DATABASE_URL=mssql+pyodbc://@x/dever?driver=ODBC+Driver+18+for+SQL+Server
   python -m alembic upgrade head --sql > ..\docs\banco-de-dados\schema_sqlserver.sql
   set DATABASE_URL=postgresql+psycopg://u:p@x/dever
   python -m alembic upgrade head --sql > ..\docs\banco-de-dados\schema_postgresql.sql
   ```

Regras ao desenhar tabelas (para continuar rodando em SQL Server e PostgreSQL): texto Unicode, dinheiro em centavos
inteiros, datas em UTC (`UTCDateTime`), sem `UNIQUE` em coluna opcional, sem `ON DELETE CASCADE`, chave estrangeira
composta `(id, merchant_id)` para garantir que dados de uma loja não apontem para outra.

## Convenções

- Texto que o usuário vê: **português**. Código, nomes de tabelas e de funções: inglês.
- Regra de negócio fica em `service.py` (ou `ops.py`), nunca em `router.py`.
- Todo acesso a dados de loja filtra por `merchant_id` (veja `deps.Ctx`).
- Mudar estoque **só** pelas funções de `inventory/service.py` (elas gravam o livro-razão e o evento de saída).
- Erros esperados são `AppError` (e filhos) com mensagem em português para o cliente.

## Importar dados do sistema antigo (código)

`backend/dever_api/legacy_import.py`. Lê o `estoque.db` antigo (SQLite) e a pasta `media`, monta o saldo inicial de modo
que o livro-razão feche, e traz vendas, devoluções, pedidos (mesmos tokens) e configurações. Teste: `tests/test_legacy_import.py`.
Pode ser apagado depois que todos os dados antigos forem trazidos.
