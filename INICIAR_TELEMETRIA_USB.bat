@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo   EXPOSIS 2026 - TELEMETRIA EN VIVO VIA CABLE USB
echo ============================================================
echo [*] Conectando telemetria directa del ESP32 por cable USB...
echo [*] Dispositivo: esp32-01 en COM5 @ 115200 baudios
echo [*] Broker EMQX: 127.0.0.1:1884 (Topico: glp/esp32-01/telemetry)
echo [*] Visualizador: http://localhost:5173 (Modo LIVE)
echo ============================================================
echo Presione Ctrl+C en cualquier momento para detener el puente.
echo ============================================================
echo.

REM Ensure current working directory is project root
cd /d "%~dp0"

.\.venv\Scripts\python.exe scripts\usb_serial_bridge.py --port COM5 --mqtt-port 1884

pause
