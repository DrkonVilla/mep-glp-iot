@echo off
setlocal enabledelayedexpansion
title Enlace Cloudflare 24 Horas - EMQX Dashboard

echo ============================================================
echo   ENLACE PUBLICO DE LARGA DURACION (CLOUDFLARE TUNNEL)
echo   Duracion: Continuo (sin limite de 60 minutos)
echo ============================================================
echo.

REM Ir a la raiz del proyecto
cd /d "%~dp0"

REM 1. Asegurar que EMQX este activo
echo [*] Verificando que EMQX este en ejecucion...
docker compose -f docker\docker-compose.yml up -d mep_emqx >nul 2>&1

REM 2. Comprobar que responda el puerto 18083
echo [*] Comprobando dashboard local...
:CHECK_PORT
timeout /t 2 /nobreak >nul
curl -s -o nul http://localhost:18083/ >nul 2>&1
if %errorlevel% neq 0 (
    echo [*] Esperando respuesta de EMQX...
    goto CHECK_PORT
)

echo.
echo ============================================================
echo   CREDENCIALES PARA EL DOCENTE:
echo   - Usuario:    admin
echo   - Contrasena: public
echo ============================================================
echo.
echo [*] Iniciando Tunel Cloudflare...
echo [*] Busca en las lineas siguientes el enlace que termina en:
echo     https://......trycloudflare.com
echo.
echo [*] Copia ese enlace y enviaselo al docente.
echo [!] IMPORTANTE: No cierres esta ventana ni suspendas la PC para que dure 24 horas.
echo ============================================================
echo.
if not exist "tools\cloudflared.exe" (
    echo [*] No se encontro cloudflared.exe localmente. Descargando automaticamente...
    if not exist "tools" mkdir tools
    curl -L --progress-bar -o tools\cloudflared.exe https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe
)

.\tools\cloudflared.exe tunnel --url http://localhost:18083

pause
