@echo off
title Detener Telemetria Demo
echo [*] Deteniendo generador de telemetria...
powershell -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*telemetry_generator.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
echo [OK] Generador detenido.
timeout /t 2 /nobreak >nul
