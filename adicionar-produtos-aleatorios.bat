@echo off
chcp 65001 >nul
title Dever - cadastrar produtos aleatorios
cd /d "%~dp0"
echo.
echo  Este programa cadastra produtos ficticios (com foto desenhada e estoque) para voce testar a loja.
echo  Eles aparecem como "Marca exemplo". Para tirar todos: Primeiros passos ^> Apagar exemplos.
echo.
set "QTD=30"
set /p QTD=Quantos produtos? (Enter = 30): 
if not exist ".venv\Scripts\python.exe" ( echo Rode antes o iniciar.bat. & pause & exit /b 1 )
pushd backend
"..\.venv\Scripts\python.exe" -m dever_api.cli random-products --count %QTD%
popd
echo.
pause
