@echo off
cd /d "%~dp0"
title MEP GLP-IoT - Tunel Publico HTTPS (Cloudflare)

echo =====================================================================
echo       ABRIENDO TUNEL PUBLICO HTTPS CON CLOUDFLARE
echo =====================================================================
echo.
echo NOTA: La ventana de "INICIAR_APP_MOVIL.bat" debe permanecer abierta.
echo.
echo Conectando con Cloudflare Tunnel (sin paginas de advertencia)...
echo =====================================================================
echo Copia el enlace HTTPS terminado en .trycloudflare.com
echo y pegalo en tu navegador o en www.pwabuilder.com para generar el APK.
echo =====================================================================
echo.

cloudflared.exe tunnel --url http://127.0.0.1:8100

pause
