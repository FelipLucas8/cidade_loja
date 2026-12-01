@echo off
chcp 65001 >nul
title Dever - loja e estoque
cd /d "%~dp0"
echo.
echo  ===== Dever: loja online e estoque =====
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo  Falta instalar o Python. Baixe em https://www.python.org/downloads/ e marque "Add python.exe to PATH".
  pause & exit /b 1
)
where node >nul 2>nul
if errorlevel 1 (
  echo  Falta instalar o Node.js ^(versao LTS^). Baixe em https://nodejs.org/
  pause & exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo  Primeira vez: preparando o Python. Pode levar alguns minutos...
  python -m venv .venv || (echo Nao consegui criar o ambiente Python. & pause & exit /b 1)
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
  ".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt || (echo Falha ao instalar os pacotes do Python. & pause & exit /b 1)
)

if not exist "frontend\node_modules" (
  echo  Primeira vez: preparando o site. Pode levar alguns minutos...
  pushd frontend
  call npm install || (echo Falha ao instalar os pacotes do site. & popd & pause & exit /b 1)
  popd
)

pushd backend
"..\.venv\Scripts\python.exe" -m dever_api.cli prepare
if errorlevel 3 "..\.venv\Scripts\python.exe" -m dever_api.cli prepare
if errorlevel 1 if not errorlevel 3 (echo Algo deu errado na preparacao do banco. Leia a mensagem acima. & popd & pause & exit /b 1)
popd

echo.
echo  Abrindo a API e o site em janelas separadas. NAO feche as janelas pretas enquanto usar.
start "Dever - API" /D "%~dp0backend" cmd /k "..\.venv\Scripts\python.exe -m uvicorn dever_api.main:app --port 8000"
start "Dever - Site" /D "%~dp0frontend" cmd /k "npm run dev"

echo  Aguardando o site iniciar...
timeout /t 12 /nobreak >nul
start "" "http://localhost:3000/admin"
echo.
echo  Painel:  http://localhost:3000/admin
echo  Loja:    http://localhost:3000
echo.
pause
