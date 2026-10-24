@echo off
setlocal enabledelayedexpansion
title Panel de Administracion EMQX - MEP GLP IoT

echo ============================================================
echo   MEP GLP-IoT - PANEL DE ADMINISTRACION WEB (EMQX)
echo ============================================================
echo.

REM Ir a la raiz del proyecto
cd /d "%~dp0"

REM 1. Verificar Docker Daemon
echo [*] Verificando Docker Desktop...
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Docker no esta en ejecucion. Intentando iniciar Docker Desktop...
    start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    echo [*] Esperando que el motor de Docker responda...
    :WAIT_DOCKER
    timeout /t 3 /nobreak >nul
    docker info >nul 2>&1
    if %errorlevel% neq 0 goto WAIT_DOCKER
    echo [OK] Docker Desktop activo.
) else (
    echo [OK] Docker Desktop detectado y listo.
)

echo.
REM 2. Levantar el stack completo o mep_emqx
echo [*] Iniciando contenedor mep_emqx...
docker compose -f docker\docker-compose.yml up -d mep_emqx

echo.
REM 3. Esperar que el puerto 18083 este respondiendo
echo [*] Esperando respuesta del Dashboard Web...
:WAIT_PORT
timeout /t 2 /nobreak >nul
curl -s -o nul http://localhost:18083/ >nul 2>&1
if %errorlevel% neq 0 (
    echo [*] Inicializando servicios web...
    goto WAIT_PORT
)

echo.
echo ============================================================
echo   [OK] PANEL DE ADMINISTRACION LISTO PARA EL DOCENTE
echo ============================================================
echo   URL Local:    http://localhost:18083
echo   Usuario:      admin
echo   Contrasena:   public
echo ============================================================
echo.
echo [*] Abriendo el panel en el navegador...
start http://localhost:18083

echo.
echo Presione cualquier tecla para cerrar esta ventana cuando termine...
pause >nul
