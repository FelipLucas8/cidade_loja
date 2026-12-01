"""Comandos de manutenção: `python -m dever_api.cli <comando>`.

  init       cria o banco (se faltar), a loja e o usuário dono. Pede a senha no teclado.
  jobs       roda uma vez a tarefa que libera pedidos vencidos (para agendador externo).
  import-legacy  traz os dados do sistema antigo (estoque.db + fotos) para o banco novo.
  prepare    primeira vez: cria o .env, cria/atualiza as tabelas e cria o usuário dono (pergunta no teclado).
  set-password  troca a senha de um usuário do painel (esqueci a senha).
  migrate    cria/atualiza as tabelas do banco.
  demo       cadastra produtos de exemplo para testar (marcados como exemplo no nome da categoria).
  random-products [--count N]  cadastra N produtos aleatórios (padrão 30), diferentes a cada vez, marcados como exemplo.
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

from sqlalchemy.orm import Session

from .core.config import Settings
from .core.db import make_engine


def _engine():
    return make_engine(Settings.load().database_url)


def cmd_init(a) -> int:
    from .modules.merchants import service

    password = os.environ.get("DEVER_ADMIN_PASSWORD") or getpass.getpass("Senha do painel (mínimo 8 caracteres): ")
    with Session(_engine()) as s:
        m = service.bootstrap(s, email=a.email, password=password, name=a.name, store_name=a.store)
        s.commit()
        print(f"Loja pronta: {m.trade_name} (id {m.id}). Entre no painel com {a.email}.")
    return 0


def _migrate() -> None:
    from alembic import command
    from alembic.config import Config

    backend = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend / "migrations"))
    command.upgrade(cfg, "head")


def cmd_migrate(_a) -> int:
    _migrate()
    print("Banco atualizado.")
    return 0


ENV_TEMPLATE = """# Configuração do Dever. Este arquivo é só seu: não envie para ninguém nem para o GitHub.
# Banco de dados. Escolha UMA linha (as outras ficam com # na frente).

# 1) Teste rápido, sem instalar nada (um arquivo na pasta 'dados')
DATABASE_URL=sqlite:///{db}

# 2) SQL Server do seu computador (crie antes um banco vazio chamado dever)
# DATABASE_URL=mssql+pyodbc://@localhost/dever?driver=ODBC+Driver+18+for+SQL+Server&trusted_connection=yes&TrustServerCertificate=yes

# 3) Azure SQL (usuário e senha)
# DATABASE_URL=mssql+pyodbc://USUARIO:SENHA@SERVIDOR.database.windows.net/dever?driver=ODBC+Driver+18+for+SQL+Server

# Pasta das fotos dos produtos
MEDIA_DIR={media}

# Chave que protege o login do painel. Foi gerada para você. Não compartilhe.
SESSION_SECRET={secret}

# Mude para 1 quando o site estiver em https (Azure)
COOKIE_SECURE=0

# WhatsApp: mensagem automática de compra (opcional). Sem isto, você envia pelo painel (WhatsApp).
# Precisa de conta na WhatsApp Business Platform (Meta), com um número só de acompanhamento.
# WHATSAPP_MODE=meta
# WHATSAPP_PHONE_ID=
# WHATSAPP_TOKEN=
"""


def cmd_prepare(_a) -> int:
    import secrets

    from .core.config import ROOT
    from .modules.merchants import service
    from .modules.merchants.models import User

    env = ROOT / ".env"
    if not env.exists():
        data = ROOT / "dados"
        data.mkdir(exist_ok=True)
        env.write_text(ENV_TEMPLATE.format(db=(data / "dever.db").as_posix(), media=(data / "fotos").as_posix(), secret=secrets.token_urlsafe(32)), encoding="utf-8")
        print(f"Criei o arquivo de configuração: {env}")
        print("Reinicie este comando para ele ser lido.")
        return 3  # o iniciar.bat roda de novo
    print("Atualizando o banco…")
    _migrate()
    with Session(_engine()) as s:
        if s.query(User).first() is None:
            print("\nVamos criar o seu acesso ao painel.")
            email = input("Seu e-mail: ").strip()
            name = input("Seu nome: ").strip() or "Dono"
            store = input("Nome da loja [Dever]: ").strip() or "Dever"
            pw = getpass.getpass("Senha do painel (mínimo 8 caracteres): ")
            m = service.bootstrap(s, email=email, password=pw, name=name, store_name=store)
            s.commit()
            print(f"Loja pronta: {m.trade_name}.")
        else:
            print("Acesso ao painel já existe.")
    return 0


def cmd_set_password(a) -> int:
    from .core.security import hash_password
    from .modules.merchants.models import User

    pw = os.environ.get("DEVER_ADMIN_PASSWORD") or getpass.getpass("Nova senha (mínimo 8 caracteres): ")
    if len(pw) < 8:
        print("A senha precisa ter pelo menos 8 caracteres.")
        return 1
    with Session(_engine()) as s:
        u = s.query(User).filter(User.email == a.email.strip().lower()).first()
        if u is None:
            print("Não achei esse e-mail.")
            return 1
        u.password_hash = hash_password(pw)
        s.commit()
    print("Senha trocada.")
    return 0


def cmd_jobs(_a) -> int:
    from .main import run_jobs_once

    print(run_jobs_once(_engine(), Settings.load()))
    return 0


def cmd_demo(_a) -> int:
    from .demo import seed_demo

    with Session(_engine()) as s:
        n = seed_demo(s, Settings.load().media_dir)
        s.commit()
    print(f"{n} produtos de exemplo cadastrados.")
    return 0


def cmd_random_products(a) -> int:
    from .demo import seed_random

    count = max(1, min(a.count, 200))
    with Session(_engine()) as s:
        n = seed_random(s, Settings.load().media_dir, count)
        s.commit()
    print(f"{n} produtos aleatórios cadastrados." + ("" if n == count else f" (pedi {count}; não há mais combinações novas de nome e cor)"))
    return 0


def cmd_import_legacy(a) -> int:
    from pathlib import Path

    from .legacy_import import import_legacy

    settings = Settings.load()
    with Session(_engine()) as s:
        rep = import_legacy(s, Path(a.data), settings.media_dir, with_demo=a.com_exemplos)
        s.commit()
    print("Importação concluída:")
    for k, v in rep.items():
        print(f"  {k}: {v}")
    return 0


def cmd_asaas_test(a) -> int:
    """Cria um QR Code Pix de R$ 1,00 no Asaas para conferir se a chave de API e a chave Pix estão certas."""
    from .modules.payments import asaas

    st = Settings.load()
    if not asaas.ready(st):
        print("Falta configurar no .env: ASAAS_API_KEY, ASAAS_PIX_KEY e ASAAS_WEBHOOK_TOKEN (e ASAAS_ENV=sandbox ou production).")
        return 1
    try:
        res = asaas.create_pix_qr(st, value_cents=100, description="Teste Cidade Loja", ttl_seconds=600)
    except RuntimeError as exc:
        print(f"Não deu certo: {exc}")
        return 1
    print(f"Funcionou ({st.asaas_env}). QR Code {res['id']} criado. Pix copia e cola:")
    print(res["payload"])
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="dever_api.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--email", required=True)
    i.add_argument("--name", default="Dono")
    i.add_argument("--store", default="Dever")
    i.set_defaults(fn=cmd_init)
    sub.add_parser("jobs").set_defaults(fn=cmd_jobs)
    sp = sub.add_parser("set-password")
    sp.add_argument("--email", required=True)
    sp.set_defaults(fn=cmd_set_password)
    sub.add_parser("prepare").set_defaults(fn=cmd_prepare)
    sub.add_parser("migrate").set_defaults(fn=cmd_migrate)
    im = sub.add_parser("import-legacy", help="traz os dados do sistema antigo (pasta data com estoque.db e media)")
    im.add_argument("--data", required=True, help="pasta 'data' do sistema antigo")
    im.add_argument("--com-exemplos", action="store_true", help="também importa os produtos de exemplo")
    im.set_defaults(fn=cmd_import_legacy)
    sub.add_parser("demo").set_defaults(fn=cmd_demo)
    rp = sub.add_parser("random-products")
    rp.add_argument("--count", type=int, default=30)
    rp.set_defaults(fn=cmd_random_products)
    sub.add_parser("asaas-test", help="testa a ligação com o Asaas").set_defaults(fn=cmd_asaas_test)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
