@echo off
cd /d "%~dp0"
title MEP GLP-IoT - Publicador HTTPS Cloudflare

echo =====================================================================
echo    LANZANDO SERVIDOR Y TUNEL CLOUDFLARE HTTPS (MEP GLP-IoT)
echo =====================================================================
echo.
echo 1. Asegurando que el servidor de la app movil este activo en el puerto 8100...
start "MEP GLP-IoT - Servidor Python" cmd /k "title MEP GLP-IoT Servidor & .venv\Scripts\python.exe mobile_app\server.py"

echo 2. Esperando 2 segundos para inicializar el servidor...
timeout /t 2 /nobreak >nul

echo 3. Conectando con Cloudflare Tunnel (100%% libre de advertencias y 100%% compatible con PWABuilder)...
echo =====================================================================
echo  BUSCA ABAJO EL ENLACE QUE COMIENZA CON:
echo  https://....trycloudflare.com
echo.
echo  Copia ese enlace y pegalo en https://www.pwabuilder.com
echo  para descargar tu archivo APK directamente.
echo =====================================================================
echo.

cloudflared.exe tunnel --url http://127.0.0.1:8100

pause
