@echo off
setlocal enabledelayedexpansion
title MEP GLP-IoT - SERVIDOR DE APLICACION MOVIL (PORT 8090)

cd /d "%~dp0"

echo ======================================================================
echo    MEP GLP-IoT: APLICACION MOVIL DE MONITOREO, CONSULTA Y CONFIGURACION
echo ======================================================================
echo.

for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do (
    set IP=%%a
    set IP=!IP:~1!
    echo   [*] Accede desde tu Celular (conectado al mismo Wi-Fi):
    echo       http://!IP!:8090
)
echo.
echo   [*] Accede desde esta PC:
echo       http://localhost:8090
echo.

start http://localhost:8090

if exist ".\.venv\Scripts\python.exe" (
    .\.venv\Scripts\python.exe mobile_app\server.py --port 8090 --serial-port COM5
) else (
    python mobile_app\server.py --port 8090 --serial-port COM5
)
pause
