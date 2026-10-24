@echo off
setlocal enabledelayedexpansion
title Generador de Link Web para el Docente - EMQX Dashboard

echo ============================================================
echo   GENERADOR DE ENLACE PUBLICO (1-CLIC) PARA EL DOCENTE
echo ============================================================
echo.

REM Ir a la raiz del proyecto
cd /d "%~dp0"

REM 1. Asegurar que EMQX este activo
echo [*] Verificando que EMQX este en ejecucion...
docker compose -f docker\docker-compose.yml up -d mep_emqx >nul 2>&1

REM 2. Comprobar conectividad local
curl -s -o nul http://localhost:18083/ >nul 2>&1
if %errorlevel% neq 0 (
    echo [*] Esperando que EMQX inicialice...
    timeout /t 5 /nobreak >nul
)

echo.
echo ============================================================
echo   INSTRUCCIONES PARA EL DOCENTE:
echo   - Usuario:    admin
echo   - Contrasena: public
echo ============================================================
echo.
echo [*] Conectando tunel seguro HTTPS...
echo [*] Copia el enlace HTTPS que aparecera a continuacion y enviaselo al docente:
echo.
ssh -o StrictHostKeyChecking=no -p 443 -R0:localhost:18083 a.pinggy.io

pause
