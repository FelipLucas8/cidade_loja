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
python -m dever_api.cli migrate
exec python -m uvicorn dever_api.main:app --host 0.0.0.0 --port "${PORT:-8000}"
