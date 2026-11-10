@echo off
cd /d "%~dp0"
title MEP GLP-IoT - App Movil

if exist ".venv\Scripts\python.exe" goto RUN

echo Primera ejecucion: preparando entorno Python, espere un momento...
py -m venv .venv
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if not exist ".venv\Scripts\python.exe" goto NOPYTHON
".venv\Scripts\python.exe" -m pip install -q -r host\requirements.txt

:RUN
".venv\Scripts\python.exe" mobile_app\server.py
pause
goto END

:NOPYTHON
echo No se encontro Python. Instale Python 3.10 o superior desde python.org y vuelva a ejecutar.
pause

:END
