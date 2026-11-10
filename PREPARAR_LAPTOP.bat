@echo off
setlocal enabledelayedexpansion
title MEP GLP-IoT - INSTALADOR AUTOMATICO PARA CUALQUIER LAPTOP

cd /d "%~dp0"

echo ======================================================================
echo    MEP GLP-IoT: CONFIGURACION AUTOMATICA EN NUEVA LAPTOP
echo ======================================================================
echo.

REM 1. Crear entorno virtual .venv si no existe
if not exist ".\.venv\Scripts\python.exe" (
    echo [1/3] Creando entorno virtual .venv...
    where py >nul 2>&1
    if !errorlevel! equ 0 (
        py -m venv .venv
    ) else (
        python -m venv .venv
    )
) else (
    echo [1/3] Entorno virtual .venv ya existe.
)

REM 2. Instalar dependencias de Python
echo [2/3] Instalando dependencias de Python (requirements.txt)...
.\.venv\Scripts\python.exe -m pip install --upgrade pip -q
.\.venv\Scripts\pip.exe install -r requirements.txt -q
echo   [OK] Librerias Python instaladas correctamente.

REM 3. Instalar dependencias del Gemelo Digital 3D si existe Node.js
echo [3/3] Verificando dependencias del Gemelo Digital 3D (Node.js)...
where npm >nul 2>&1
if %errorlevel% equ 0 (
    if not exist "exposis_twin\frontend\node_modules" (
        echo   [*] Instalando paquetes de exposis_twin\frontend...
        pushd exposis_twin\frontend
        call npm install --silent
        popd
    )
    echo   [OK] Gemelo Digital 3D listo.
) else (
    echo   [AVISO] Node.js no detectado; la App Movil y todo el backend Python funcionan sin Node.js.
)

echo.
echo ======================================================================
echo   LISTO! Ahora puedes ejecutar cualquiera de estos accesos directos:
echo     1. INICIAR_APP_MOVIL.bat       (Abre la App Movil en vivo en :8090)
echo     2. INICIAR_PRESENTACION.bat    (Levanta Docker + EMQX + Gemelo 3D)
echo     3. VERIFICAR_PRESENTACION.bat  (Verifica todo el sistema)
echo ======================================================================
pause
