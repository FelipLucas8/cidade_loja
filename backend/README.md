# Dever API (backend)

API em Python (FastAPI + SQLAlchemy + Alembic). A documentação completa está em [`../docs`](../docs/README.md):
arquitetura em `02-arquitetura.md`, banco em `03-banco-de-dados.md`, endereços em `05-api.md`.

```
dever_api/      código (core, lib, modules/*)
migrations/     versões do banco (Alembic)
tests/          testes automáticos
```

## Comandos

```
pip install -r requirements-dev.txt
python -m dever_api.cli prepare        # primeira vez: .env, tabelas e usuário dono
python -m dever_api.cli migrate        # criar/atualizar tabelas
python -m dever_api.cli set-password --email voce@email.com
python -m dever_api.cli import-legacy --data "C:\caminho\dever-estoque\data"
python -m dever_api.cli jobs           # libera reservas vencidas (a API já faz isso a cada 5 min)
python -m uvicorn dever_api.main:app --reload --port 8000
python -m pytest                       # testes (SQLite; TEST_DATABASE_URL para PostgreSQL)
```

O banco vem de `DATABASE_URL` (arquivo `.env` na pasta principal). Exemplos em `dever_api/core/config.py`.
