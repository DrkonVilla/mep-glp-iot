#!/usr/bin/env bash
cd "$(dirname "$0")"

echo "====================================================================="
echo "       INICIANDO APP MOVIL MEP GLP-IoT (macOS / Linux)"
echo "====================================================================="

if [ ! -f ".venv/bin/python" ]; then
    echo "Primera ejecucion: preparando entorno virtual Python (.venv)..."
    python3 -m venv .venv 2>/dev/null || python -m venv .venv
    if [ ! -f ".venv/bin/python" ]; then
        echo "[ERROR] No se pudo crear el entorno virtual."
        echo "Asegurate de tener Python 3 instalado (brew install python o desde python.org)."
        exit 1
    fi
    echo "Instalando dependencias necesarias..."
    .venv/bin/python -m pip install -q -r requirements.txt
fi

echo "Iniciando servidor de App Movil MEP GLP-IoT..."
.venv/bin/python mobile_app/server.py
