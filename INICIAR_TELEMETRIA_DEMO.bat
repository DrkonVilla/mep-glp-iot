@echo off
title Generador de Telemetria en Vivo - ESP32
cd /d "%~dp0"
echo ============================================================
echo   GENERADOR DE TELEMETRIA CONTINUA (1 paquete / segundo)
echo   Dispositivo emulado: esp32-01
echo ============================================================
echo.
.\.venv\Scripts\python.exe scripts\telemetry_generator.py
pause
