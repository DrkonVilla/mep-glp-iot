#!/usr/bin/env bash
cd "$(dirname "$0")"

echo "====================================================================="
echo "       SUBIENDO FIRMWARE MEP GLP-IoT AL ESP32 (macOS / Linux)"
echo "====================================================================="
echo ""

PIO_BIN=""
if [ -f ".venv/bin/platformio" ]; then
    PIO_BIN=".venv/bin/platformio"
elif command -v platformio &> /dev/null; then
    PIO_BIN="platformio"
elif command -v pio &> /dev/null; then
    PIO_BIN="pio"
elif [ -f ".venv/bin/python" ]; then
    echo "[INFO] Instalando PlatformIO en .venv..."
    .venv/bin/python -m pip install -q platformio
    if [ -f ".venv/bin/platformio" ]; then
        PIO_BIN=".venv/bin/platformio"
    fi
fi

if [ -z "$PIO_BIN" ]; then
    echo "[ERROR] No se encontro PlatformIO. Ejecuta primero ./iniciar_app_movil.sh"
    exit 1
fi

echo "[OK] PlatformIO detectado: $PIO_BIN"
echo "Conecta tu placa ESP32 por USB (Mac usara /dev/cu.usbserial o similar)..."
echo "Compilando firmware y subiendo al ESP32..."
echo ""

cd firmware
"$PIO_BIN" run -e esp32dev -t upload
UPLOAD_CODE=$?
cd ..

echo ""
if [ $UPLOAD_CODE -eq 0 ]; then
    echo "====================================================================="
    echo "  [EXITO] Firmware subido correctamente al ESP32!"
    echo "====================================================================="
else
    echo "====================================================================="
    echo "  [AVISO] Si fallo la subida:"
    echo "  1. Cierra la App Movil para liberar el puerto USB."
    echo "  2. En algunos Mac, debes permitir el accesorio USB en Preferencias del Sistema -> Privacidad y Seguridad."
    echo "====================================================================="
fi
