@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo   EXPOSIS 2026 - DETENIENDO GEMELO DIGITAL
echo ============================================================

echo [*] Buscando y cerrando proceso en puerto 8765 (Twin Gateway)...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8765 ^| findstr LISTENING') do (
    echo [*] Finalizando Gateway PID %%a...
    taskkill /F /PID %%a >nul 2>&1
)

echo [*] Buscando y cerrando proceso en puerto 5173 (Frontend Vite)...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173 ^| findstr LISTENING') do (
    echo [*] Finalizando Frontend PID %%a...
    taskkill /F /PID %%a >nul 2>&1
)

echo [OK] Procesos del Gemelo Digital detenidos ordenadamente.
echo (Los contenedores Docker permanecen intactos sin perdida de estado).
echo ============================================================
