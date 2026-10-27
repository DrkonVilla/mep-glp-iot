@echo off
setlocal enabledelayedexpansion
title MEP GLP-IoT - VERIFICADOR DE ENTORNO DE PRESENTACION

echo ======================================================================
echo    MEP GLP-IoT: VERIFICACION INTEGRAL DEL ENTORNO DE PRESENTACION
echo ======================================================================
echo.

cd /d "%~dp0"

set ERRORS=0
set WARNINGS=0

REM 1. Verificar Docker Daemon
echo [1/10] Verificando Docker Daemon...
docker info >nul 2>&1
if %errorlevel% equ 0 (
    echo   [OK] Docker Daemon operativo.
) else (
    echo   [FALLO] Docker Daemon no esta en ejecucion.
    set /a ERRORS+=1
)

REM 2. Verificar Contenedores MEP
echo [2/10] Verificando Contenedores Docker [mep_emqx, mep_net_proxy, mep_decision_service]...
docker ps --filter "name=mep_emqx" --filter "status=running" -q | findstr . >nul 2>&1
if %errorlevel% equ 0 (
    echo   [OK] mep_emqx: Activo
) else (
    echo   [FALLO] mep_emqx no esta activo.
    set /a ERRORS+=1
)

docker ps --filter "name=mep_net_proxy" --filter "status=running" -q | findstr . >nul 2>&1
if %errorlevel% equ 0 (
    echo   [OK] mep_net_proxy: Activo
) else (
    echo   [FALLO] mep_net_proxy no esta activo.
    set /a ERRORS+=1
)

docker ps --filter "name=mep_decision_service" --filter "status=running" -q | findstr . >nul 2>&1
if %errorlevel% equ 0 (
    echo   [OK] mep_decision_service: Activo
) else (
    echo   [FALLO] mep_decision_service no esta activo.
    set /a ERRORS+=1
)

REM 3. Verificar Puertos de Red
echo [3/10] Verificando Puertos MQTT y Dashboard [1883, 1884, 18083]...
powershell -Command "try { $t1 = Test-NetConnection -ComputerName 127.0.0.1 -Port 1883 -WarningAction SilentlyContinue; if ($t1.TcpTestSucceeded) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
if %errorlevel% equ 0 (
    echo   [OK] Puerto 1883 - Ruta proxy ESP32 - abierto.
) else (
    echo   [FALLO] Puerto 1883 no responde.
    set /a ERRORS+=1
)

powershell -Command "try { $t2 = Test-NetConnection -ComputerName 127.0.0.1 -Port 1884 -WarningAction SilentlyContinue; if ($t2.TcpTestSucceeded) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
if %errorlevel% equ 0 (
    echo   [OK] Puerto 1884 - Ruta directa EMQX - abierto.
) else (
    echo   [FALLO] Puerto 1884 no responde.
    set /a ERRORS+=1
)

powershell -Command "try { $t3 = Invoke-WebRequest -Uri 'http://localhost:18083' -UseBasicParsing -TimeoutSec 2; if ($t3.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
if %errorlevel% equ 0 (
    echo   [OK] Puerto 18083 - Dashboard EMQX - responde HTTP 200.
) else (
    echo   [FALLO] Puerto 18083 Dashboard EMQX no responde.
    set /a ERRORS+=1
)

REM 4. Verificar Python y Entorno Virtual
echo [4/10] Verificando interprete Python y entorno virtual...
if exist ".\.venv\Scripts\python.exe" (
    set PYTHON_EXE=.\.venv\Scripts\python.exe
    for /f "tokens=*" %%v in ('!PYTHON_EXE! -V') do echo   [OK] Entorno virtual .venv detectado: %%v
) else (
    set PYTHON_EXE=python
    where python >nul 2>&1
    if %errorlevel% equ 0 (
        for /f "tokens=*" %%v in ('python -V') do echo   [AVISO] Usando Python global: %%v
        set /a WARNINGS+=1
    ) else (
        echo   [FALLO] No se encontro ejecutable de Python.
        set /a ERRORS+=1
    )
)

REM 5. Verificar Dependencias Python
echo [5/10] Verificando dependencias clave [paho-mqtt, matplotlib, numpy, pandas, pytest]...
!PYTHON_EXE! -c "import paho.mqtt, matplotlib, numpy, pandas, pytest; print('OK')" >nul 2>&1
if %errorlevel% equ 0 (
    echo   [OK] Dependencias instaladas y verificadas.
) else (
    echo   [FALLO] Faltan librerias Python requeridas: paho-mqtt, matplotlib, numpy, pandas, pytest.
    set /a ERRORS+=1
)

REM 6. Verificar Script de Matriz de Simulacion
echo [6/10] Verificando script de simulacion [scripts/run_simulation_matrix.py]...
if exist "scripts\run_simulation_matrix.py" (
    echo   [OK] scripts\run_simulation_matrix.py disponible.
) else (
    echo   [FALLO] No se encontro scripts\run_simulation_matrix.py.
    set /a ERRORS+=1
)

REM 7. Verificar Directorios y Archivos de Evidencias
echo [7/10] Verificando estructura de evidencias [evidence/02_simulation]...
set MISSING_EVIDENCE=0
for %%c in (A1_B1 A1_B2 A1_B3 A2_B1 A2_B2 A2_B3) do (
    if not exist "evidence\02_simulation\%%c\trial.csv" set /a MISSING_EVIDENCE+=1
    if not exist "evidence\02_simulation\%%c\events.jsonl" set /a MISSING_EVIDENCE+=1
    if not exist "evidence\02_simulation\%%c\docker_state.txt" set /a MISSING_EVIDENCE+=1
    if not exist "evidence\02_simulation\%%c\screenshot.png" set /a MISSING_EVIDENCE+=1
)
if !MISSING_EVIDENCE! equ 0 (
    echo   [OK] Las 6 celdas de evidencia contienen trial.csv, events.jsonl, docker_state.txt y screenshot.png.
) else (
    echo   [AVISO] Faltan !MISSING_EVIDENCE! archivos de evidencia en evidence\02_simulation\.
    echo           Se regeneraran al ejecutar scripts\run_simulation_matrix.py.
    set /a WARNINGS+=1
)

REM 8. Verificar Resumen Cuantitativo
echo [8/10] Verificando resumen de resultados [simulation_summary.csv]...
if exist "evidence\02_simulation\simulation_summary.csv" (
    echo   [OK] evidence\02_simulation\simulation_summary.csv presente.
) else (
    echo   [AVISO] No se encontro simulation_summary.csv. Se creara al correr la simulacion.
    set /a WARNINGS+=1
)

REM 9. Verificar Artefactos del Paper
echo [9/10] Verificando figuras y tablas del paper [paper_artifacts]...
set MISSING_ARTIFACTS=0
if not exist "paper_artifacts\figures\Figure_1_System_Architecture.png" set /a MISSING_ARTIFACTS+=1
if not exist "paper_artifacts\figures\Figure_6_Sensor_Warmup_Characterization.png" set /a MISSING_ARTIFACTS+=1
if not exist "paper_artifacts\figures\Figure_7_Decision_Latency_Comparison.png" set /a MISSING_ARTIFACTS+=1
if not exist "paper_artifacts\figures\Figure_9_Operational_Continuity.png" set /a MISSING_ARTIFACTS+=1
if not exist "paper_artifacts\tables\Table_III_Performance_Indicators.tex" set /a MISSING_ARTIFACTS+=1

if !MISSING_ARTIFACTS! equ 0 (
    echo   [OK] Figuras principales - Fig 1, 6, 7, 9 - y tablas LaTeX disponibles.
) else (
    echo   [AVISO] Faltan !MISSING_ARTIFACTS! artefactos en paper_artifacts\.
    set /a WARNINGS+=1
)

REM 10. Verificar Gemelo Digital
echo [10/10] Verificando componentes del Gemelo Digital [exposis_twin]...
if exist "exposis_twin\START_EXPOSIS.bat" (
    if exist "exposis_twin\frontend\node_modules" (
        echo   [OK] Gemelo Digital disponible - node_modules y START_EXPOSIS.bat listos.
    ) else (
        echo   [AVISO] exposis_twin\frontend\node_modules no encontrado. Requiere npm install.
        set /a WARNINGS+=1
    )
) else (
    echo   [AVISO] exposis_twin\START_EXPOSIS.bat no disponible.
    set /a WARNINGS+=1
)

echo.
echo ======================================================================
if !ERRORS! equ 0 (
    echo                     PRESENTACION LISTA
    echo ======================================================================
    echo   Todos los servicios de software, red, broker, proxies y simulacion
    echo   estan verificados y operativos para la demostracion academica.
    if !WARNINGS! gtr 0 (
        echo   Avisos detectados: !WARNINGS! advertencias menores no criticas detalladas arriba.
    )
) else (
    echo                 PROBLEMAS DETECTADOS: !ERRORS! ERROR - ES
    echo ======================================================================
    echo   Corrija los fallos indicados arriba antes de iniciar la presentacion.
    echo   Puede ejecutar INICIAR_PRESENTACION.bat para auto-remediar Docker y puertos.
)
echo ======================================================================
echo.
pause
