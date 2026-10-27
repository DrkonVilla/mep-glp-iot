@echo off
setlocal enabledelayedexpansion
title MEP GLP-IoT - MODO PRESENTACION ACADEMICA

echo ======================================================================
echo    MEP GLP-IoT: SISTEMA DE DETECCION Y MITIGACION DE FUGAS DE GLP
echo    MODO DE INICIO AUTOMATIZADO PARA PRESENTACION ACADEMICA
echo ======================================================================
echo.

REM 1. Posicionarse en la raiz del proyecto
cd /d "%~dp0"

REM 2. Verificar Docker Desktop
echo [*] [Paso 1/7] Comprobando disponibilidad del motor Docker...
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Docker no esta en ejecucion.
    echo [*] Iniciando Docker Desktop...
    if exist "C:\Program Files\Docker\Docker\Docker Desktop.exe" (
        start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    ) else (
        echo [ERROR] No se encontro el ejecutable de Docker Desktop en C:\Program Files\Docker\Docker\
        echo Por favor abra Docker Desktop manualmente y vuelva a ejecutar este script.
        pause
        exit /b 1
    )
    
    echo [*] Esperando a que el motor Docker responda...
    set /a DOCKER_WAIT=0
    :WAIT_DOCKER_LOOP
    timeout /t 3 /nobreak >nul
    set /a DOCKER_WAIT+=3
    docker info >nul 2>&1
    if %errorlevel% neq 0 (
        if !DOCKER_WAIT! geq 60 (
            echo [ERROR] Tiempo de espera agotado esperando el motor de Docker.
            echo Verifique que Docker Desktop este abierto y funcional.
            pause
            exit /b 1
        )
        echo     - Esperando Docker... (!DOCKER_WAIT! s)
        goto WAIT_DOCKER_LOOP
    )
)
echo [OK] Motor Docker activo y respondiendo.
echo.

REM 3. Levantar contenedores Docker
echo [*] [Paso 2/7] Levantando infraestructura Docker (EMQX, proxy, decision-service)...
docker compose -f docker\docker-compose.yml up -d
if %errorlevel% neq 0 (
    echo [ERROR] Fallo al iniciar docker compose.
    pause
    exit /b 1
)
echo [OK] Contenedores desplegados correctamente.
echo.

REM 4. Esperar a que EMQX responda
echo [*] [Paso 3/7] Verificando salud del Broker MQTT EMQX (puerto 18083 / 1884)...
set /a EMQX_WAIT=0
:WAIT_EMQX_LOOP
timeout /t 2 /nobreak >nul
set /a EMQX_WAIT+=2
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://localhost:18083' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
if %errorlevel% neq 0 (
    if !EMQX_WAIT! geq 45 (
        echo [AVISO] EMQX tardo en responder HTTP, continuando con verificacion de puertos...
        goto CHECK_PORTS
    )
    echo     - Esperando inicializacion de EMQX... (!EMQX_WAIT! s)
    goto WAIT_EMQX_LOOP
)
echo [OK] Dashboard EMQX operativo en HTTP 200.
echo.

:CHECK_PORTS
REM 5. Comprobar conectividad MQTT via Smoke Test
echo [*] [Paso 4/7] Verificando puertos y rutas de red MQTT...
echo     - Puerto 1883 : Ruta proxy ESP32 a traves de mep_net_proxy (afectable por B2/B3)
echo     - Puerto 1884 : Ruta directa de telemetria/supervision hacia mep_emqx
echo     - Puerto 18083: Interfaz Web Dashboard EMQX
echo     - Puerto 8083 : MQTT sobre WebSockets

if exist ".\.venv\Scripts\python.exe" (
    .\.venv\Scripts\python.exe docker\scripts\smoke_test.py --path both
) else (
    python docker\scripts\smoke_test.py --path both
)
echo.

REM 6. Mostrar estado de los contenedores Docker
echo [*] [Paso 5/7] Estado actual de los contenedores (docker ps):
echo ----------------------------------------------------------------------
docker ps --filter "name=mep_" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
echo ----------------------------------------------------------------------
echo.

REM 7. Informar URLs para la presentacion
echo [*] [Paso 6/7] URLs y Puntos de Acceso para la Presentacion:
echo ======================================================================
echo   DASHBOARD EMQX:        http://localhost:18083
echo   Usuario Web:           admin
echo   Contrasena configurada: (Utilice las credenciales locales de su instalacion)
echo   Vistas recomendadas:   Overview / Clients / Subscriptions
echo ======================================================================
echo.

REM 8. Preguntar si se desea iniciar el Gemelo Digital como apoyo visual
echo [*] [Paso 7/7] Apoyo Visual: Gemelo Digital 3D (exposis_twin)
echo    NOTA CIENTIFICA: El gemelo digital es exclusivamente apoyo visual didactico.
echo    No genera datos cientificos ni sustituye la evidencia de la simulacion.
echo.
set /p START_TWIN="Desea iniciar el Gemelo Digital 3D ahora? [S/N] (Por defecto N): "
if /i "!START_TWIN!"=="S" (
    echo [*] Iniciando servidor del Gemelo Digital en background...
    if exist "exposis_twin\START_EXPOSIS.bat" (
        call exposis_twin\START_EXPOSIS.bat
    ) else (
        echo [!] No se encontro exposis_twin\START_EXPOSIS.bat
    )
) else (
    echo [INFO] Gemelo Digital omitido por ahora. Puede iniciarlo cuando desee con:
    echo        exposis_twin\START_EXPOSIS.bat
)
echo.

echo ======================================================================
echo   ENTORNO DE PRESENTACION LISTO
echo ======================================================================
echo.
echo Comandos rapidos para la exposicion:
echo   1. Abrir Dashboard EMQX:
echo      start http://localhost:18083
echo.
echo   2. Ejecutar la Matriz de Simulacion Funcional (6 condiciones A1/A2 x B1/B2/B3):
echo      .\.venv\Scripts\python.exe scripts\run_simulation_matrix.py
echo.
echo   3. Ver resumen cuantitativo de indicadores:
echo      evidence\02_simulation\simulation_summary.csv
echo.
echo   4. Comparar evidencias A1-B3 vs A2-B3:
echo      evidence\02_simulation\A1_B3\
echo      evidence\02_simulation\A2_B3\
echo.
echo   5. Abrir figuras del Paper:
echo      paper_artifacts\figures\
echo.

set /p OPEN_BROWSER="Desea abrir el Dashboard de EMQX en el navegador ahora? [S/N] (Por defecto S): "
if /i not "!OPEN_BROWSER!"=="N" (
    start http://localhost:18083
)

echo.
echo Presione cualquier tecla para finalizar esta ventana...
pause >nul
