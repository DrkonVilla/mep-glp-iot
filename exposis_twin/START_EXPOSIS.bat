@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo   EXPOSIS 2026 - INICIANDO GEMELO DIGITAL GLP-IoT
echo ============================================================

REM Ensure current working directory is project root
cd /d "%~dp0.."

REM Check Docker daemon
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo [ADVERTENCIA] Docker Desktop no parece estar iniciado.
    echo Asegurese de abrir Docker Desktop para la observacion MQTT en vivo.
) else (
    echo [OK] Docker Desktop detectado.
    echo [*] Verificando contenedores MEP (EMQX, proxy, decision-service)...
    docker compose -f docker\docker-compose.yml up -d >nul 2>&1
    echo [OK] Stack Docker operativo.
)

REM Start Twin Gateway
echo [*] Iniciando Twin Gateway (WebSocket: 8765, MQTT EMQX: 1884)...
start "EXPOSIS Twin Gateway" /MIN cmd /c ".\.venv\Scripts\python.exe -m exposis_twin.gateway.twin_gateway --mode SIMULATION"

REM Start Frontend
echo [*] Iniciando servidor Frontend Vite (React / Three.js)...
start "EXPOSIS Twin Frontend" /MIN cmd /c "cd exposis_twin\frontend && npm run dev"

echo [*] Esperando inicializacion de servicios (5 segundos)...
timeout /t 5 /nobreak >nul

echo [*] Abriendo Gemelo Digital en el navegador...
start http://localhost:5173

echo ============================================================
echo   GEMELO DIGITAL EN EJECUCION
echo   Frontend:  http://localhost:5173
echo   Gateway:   ws://127.0.0.1:8765
echo   EMQX:      mqtt://127.0.0.1:1884
echo ============================================================
echo   Para detener la demostracion ejecute: exposis_twin\STOP_EXPOSIS.bat
echo ============================================================
