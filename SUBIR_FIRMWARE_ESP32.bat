@echo off
setlocal enabledelayedexpansion
title Compilar y Subir Firmware ESP32 - MEP GLP-IoT
cd /d "%~dp0"

echo =====================================================================
echo       SUBIENDO FIRMWARE MEP GLP-IoT AL NODO FISICO ESP32
echo =====================================================================
echo.

set "PIO_BIN="
if exist ".venv\Scripts\platformio.exe" set "PIO_BIN=.venv\Scripts\platformio.exe"
if not defined PIO_BIN (
    where platformio >nul 2>&1
    if !errorlevel! equ 0 set "PIO_BIN=platformio"
)
if not defined PIO_BIN (
    where pio >nul 2>&1
    if !errorlevel! equ 0 set "PIO_BIN=pio"
)

if not defined PIO_BIN (
    if exist ".venv\Scripts\python.exe" (
        echo [INFO] PlatformIO no esta en .venv. Instalando automaticamente...
        ".venv\Scripts\python.exe" -m pip install -q platformio
        if exist ".venv\Scripts\platformio.exe" set "PIO_BIN=.venv\Scripts\platformio.exe"
    )
)

if not defined PIO_BIN (
    echo [ERROR] No se encontro PlatformIO ni el entorno virtual .venv.
    echo Asegurate de ejecutar primero INICIAR_APP_MOVIL.bat para preparar Python,
    echo o instala Python marcando "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)

echo [OK] PlatformIO detectado: !PIO_BIN!
echo.
echo Conecta tu placa ESP32 por cable USB a cualquier puerto (COM3, COM4, COM5, etc.)...
echo PlatformIO escaneara y detectara el puerto serie automaticamente.
echo.
echo Compilando firmware y subiendo al ESP32 (entorno esp32dev)...
cd firmware
call "!PIO_BIN!" run -e esp32dev -t upload
set "UPLOAD_CODE=!errorlevel!"
cd ..

echo.
if !UPLOAD_CODE! equ 0 (
    echo =====================================================================
    echo   [EXITO] Firmware subido correctamente al ESP32!
    echo   El microcontrolador se reiniciara y comenzara el calentamiento.
    echo =====================================================================
) else (
    echo =====================================================================
    echo   [AVISO] Si fallo la subida:
    echo   1. Cierra la App Movil o cualquier Monitor Serie para liberar el puerto COM.
    echo   2. Si tu placa requiere presionar el boton BOOT al flashear, mantenlo presionado unos segundos.
    echo   3. Vuelve a ejecutar este archivo.
    echo =====================================================================
)

echo.
pause
