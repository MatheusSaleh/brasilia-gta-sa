@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist python\python.exe goto falta
python\python.exe -X utf8 instalar.py %*
echo.
if not defined SEM_PAUSA pause
exit /b
:falta
echo Extraia o ZIP inteiro antes de abrir o INSTALAR.bat, ou baixe o pacote na pagina de Releases.
if not defined SEM_PAUSA pause
exit /b 1
