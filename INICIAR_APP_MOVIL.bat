@echo off
cd /d "%~dp0"
title MEP GLP-IoT - App Movil

if exist ".venv\Scripts\python.exe" goto RUN

echo =====================================================================
echo  Primera ejecucion: preparando entorno virtual Python (.venv)...
echo =====================================================================
py -m venv .venv >nul 2>&1
if not exist ".venv\Scripts\python.exe" python -m venv .venv >nul 2>&1
if not exist ".venv\Scripts\python.exe" goto NOPYTHON

echo Instalando dependencias necesarias (esto solo toma un minuto)...
if exist "requirements.txt" (
    ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
) else if exist "host\requirements.txt" (
    ".venv\Scripts\python.exe" -m pip install -q -r host\requirements.txt
)

:RUN
echo =====================================================================
echo       INICIANDO APP MOVIL MEP GLP-IoT
echo =====================================================================
echo.
".venv\Scripts\python.exe" mobile_app\server.py
pause
goto END

:NOPYTHON
echo =====================================================================
echo [ERROR] No se encontro Python en esta PC.
echo Por favor descarga e instala Python (version 3.10 o superior) desde python.org
echo Recuerda marcar la casilla: [x] "Add python.exe to PATH"
echo =====================================================================
pause

:END
