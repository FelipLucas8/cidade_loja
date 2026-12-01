"""Configuração por variável de ambiente. Nada de senha dentro do código.

Exemplos de DATABASE_URL:
  SQLite (desenvolvimento rápido)           sqlite:///dever.db
  SQL Server local (login do Windows)       mssql+pyodbc://@localhost/dever?driver=ODBC+Driver+18+for+SQL+Server&trusted_connection=yes&TrustServerCertificate=yes
  SQL Server / Azure SQL (usuário e senha)  mssql+pyodbc://USUARIO:SENHA@SERVIDOR.database.windows.net/dever?driver=ODBC+Driver+18+for+SQL+Server
  PostgreSQL (quando migrar)                postgresql+psycopg://USUARIO:SENHA@SERVIDOR/dever
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_URL = "sqlite:///dever_api.db"
DEFAULT_SECRET = "troque-esta-chave-em-producao"
ROOT = Path(__file__).resolve().parents[3]  # pasta do projeto (acima de backend/)


def load_env_file() -> None:
    """Lê o arquivo .env (na pasta do projeto ou em backend/). Variáveis já definidas no sistema têm prioridade."""
    for folder in (ROOT, ROOT / "backend"):
        f = folder / ".env"
        if not f.is_file():
            continue
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            os.environ.setdefault(k.strip(), v)


load_env_file()


def database_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_URL)


@dataclass(frozen=True)
class Settings:
    database_url: str
    media_dir: Path
    session_secret: str
    cookie_secure: bool
    session_hours: int
    run_jobs: bool
    # WhatsApp (mensagem automática de compra). 'manual' = a loja envia pelo painel; 'meta' = envio automático pela API oficial.
    whatsapp_mode: str = "manual"
    whatsapp_token: str = ""
    whatsapp_phone_id: str = ""
    whatsapp_template: str = "dever_confirmacao_compra"
    whatsapp_lang: str = "pt_BR"
    # Asaas (Pix com confirmação automática). Vazio = Pix manual, como antes.
    asaas_api_key: str = ""
    asaas_env: str = "sandbox"  # 'sandbox' (teste) ou 'production'
    asaas_pix_key: str = ""  # chave Pix cadastrada na conta Asaas que recebe o dinheiro
    asaas_webhook_token: str = ""  # o mesmo token (32+ caracteres) configurado no webhook do Asaas

    @staticmethod
    def load(**override) -> "Settings":
        env = os.environ
        values = dict(
            database_url=database_url(),
            media_dir=Path(env.get("MEDIA_DIR", "media")),
            session_secret=env.get("SESSION_SECRET", "troque-esta-chave-em-producao"),
            cookie_secure=env.get("COOKIE_SECURE", "0") == "1",  # use 1 quando o site tiver https
            session_hours=int(env.get("SESSION_HOURS", "168")),
            run_jobs=env.get("RUN_JOBS", "1") == "1",  # tarefa que libera reservas vencidas
            whatsapp_mode=env.get("WHATSAPP_MODE", "manual").strip().lower(),
            whatsapp_token=env.get("WHATSAPP_TOKEN", "").strip(),
            whatsapp_phone_id=env.get("WHATSAPP_PHONE_ID", "").strip(),
            whatsapp_template=env.get("WHATSAPP_TEMPLATE", "dever_confirmacao_compra").strip(),
            whatsapp_lang=env.get("WHATSAPP_LANG", "pt_BR").strip(),
            asaas_api_key=env.get("ASAAS_API_KEY", "").strip(),
            asaas_env=env.get("ASAAS_ENV", "sandbox").strip().lower(),
            asaas_pix_key=env.get("ASAAS_PIX_KEY", "").strip(),
            asaas_webhook_token=env.get("ASAAS_WEBHOOK_TOKEN", "").strip(),
        )
        values.update(override)
        st = Settings(**values)
        if st.cookie_secure and st.session_secret == DEFAULT_SECRET:
            raise RuntimeError("Defina SESSION_SECRET com uma chave longa e secreta antes de publicar o site (COOKIE_SECURE=1).")
        return st
