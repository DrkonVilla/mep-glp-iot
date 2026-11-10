@echo off
setlocal enabledelayedexpansion
title MEP GLP-IoT - SERVIDOR DE APLICACION MOVIL (PORT 8090)

cd /d "%~dp0"

echo ======================================================================
echo    MEP GLP-IoT: APLICACION MOVIL DE MONITOREO, CONSULTA Y CONFIGURACION
echo ======================================================================
echo.

REM 1. Detectar o crear entorno Python automaticamente en cualquier laptop
set PYTHON_EXE=
if exist ".\.venv\Scripts\python.exe" (
    set PYTHON_EXE=.\.venv\Scripts\python.exe
) else (
    where python >nul 2>&1
    if !errorlevel! equ 0 (
        set PYTHON_EXE=python
    ) else (
        where py >nul 2>&1
        if !errorlevel! equ 0 (
            set PYTHON_EXE=py
        ) else (
            echo [ERROR] No se encontro Python instalado en esta laptop.
            pause
            exit /b 1
        )
    )
)

echo [*] Usando interprete Python: !PYTHON_EXE!
echo.

for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do (
    set IP=%%a
    set IP=!IP:~1!
    echo   [*] Para abrir en tu Celular (mismo Wi-Fi):  http://!IP!:8090
)
echo   [*] Para abrir en esta Laptop/PC:            http://localhost:8090
echo.

REM Abrir navegador automaticamente despues de 2 segundos en segundo plano
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://localhost:8090"

!PYTHON_EXE! mobile_app\server.py --port 8090 --serial-port COM5
pause
