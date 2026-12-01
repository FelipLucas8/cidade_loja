@echo off
chcp 65001 >nul
title Dever - importar dados do sistema antigo
cd /d "%~dp0"
echo.
echo  Este programa traz os produtos, fotos, vendas e pedidos do sistema antigo para o novo.
echo  Rode UMA vez, com o painel ja criado (iniciar.bat) e a API desligada ^(feche as janelas pretas^).
echo.
set "ANTIGO=%~dp0..\dever-estoque\data"
if not exist "%ANTIGO%\estoque.db" (
  echo  Nao achei %ANTIGO%\estoque.db
  set /p ANTIGO=Digite a pasta "data" do sistema antigo: 
)
if not exist "%ANTIGO%\estoque.db" ( echo Pasta invalida. & pause & exit /b 1 )
echo  Vou importar de: %ANTIGO%
set /p OK=Continuar? (S/N): 
if /i not "%OK%"=="S" exit /b 0
pushd backend
"..\.venv\Scripts\python.exe" -m dever_api.cli import-legacy --data "%ANTIGO%"
popd
echo.
pause
