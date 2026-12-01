#!/bin/bash
# Comando de inicialização da API no Azure App Service (Linux, Python).
# Configure no portal: Configuration > General settings > Startup Command:  bash startup.sh
#
# 1) Instala o driver ODBC 18 do SQL Server (necessário só se DATABASE_URL for mssql+pyodbc).
#    Segue o roteiro da Microsoft para Debian/Ubuntu. NÃO foi testado numa conta Azure real.
# 2) Atualiza as tabelas do banco.
# 3) Liga a API na porta que o App Service espera.
set -e

if [[ "${DATABASE_URL:-}" == mssql* ]] && ! odbcinst -q -d 2>/dev/null | grep -q "ODBC Driver 18"; then
  echo "Instalando ODBC Driver 18 for SQL Server..."
  . /etc/os-release
  curl -sSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg
  echo "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft-prod.gpg] https://packages.microsoft.com/debian/${VERSION_ID%%.*}/prod ${VERSION_CODENAME} main" > /etc/apt/sources.list.d/mssql-release.list
  apt-get update
  ACCEPT_EULA=Y apt-get install -y msodbcsql18 unixodbc-dev
fi

mkdir -p "${MEDIA_DIR:-/home/data/fotos}"

# Se o banco for SQLite (só para teste), cria a pasta dele. Use um caminho dentro de /home, que não se apaga ao reiniciar.
# Exemplo de DATABASE_URL:  sqlite:////home/data/dever.db   (quatro barras: a última é a raiz do disco)
if [[ "${DATABASE_URL:-}" == sqlite:////* ]]; then
  mkdir -p "$(dirname "${DATABASE_URL#sqlite:///}")"
fi

python -m dever_api.cli migrate

# Primeira vez, sem precisar de terminal: se estas duas variáveis existirem, cria a loja e o dono (não faz nada se já existir).
# Depois do primeiro acesso, apague DEVER_ADMIN_PASSWORD das configurações do App Service.
if [[ -n "${DEVER_ADMIN_EMAIL:-}" && -n "${DEVER_ADMIN_PASSWORD:-}" ]]; then
  python -m dever_api.cli init --email "$DEVER_ADMIN_EMAIL" --name "${DEVER_ADMIN_NAME:-Dono}" --store "${DEVER_STORE_NAME:-Cidade Loja}"
fi

# A porta vem do App Service (WEBSITES_PORT). Sem ela, usa 8000.
exec python -m uvicorn dever_api.main:app --host 0.0.0.0 --port "${WEBSITES_PORT:-${PORT:-8000}}"
