#!/bin/sh
set -eu
TARGET_HOST="${TARGET_HOST:-emqx}"
TARGET_PORT="${TARGET_PORT:-1883}"
LISTEN_PORT="${LISTEN_PORT:-1883}"
echo "MEP MQTT impairment proxy :${LISTEN_PORT} -> ${TARGET_HOST}:${TARGET_PORT}"
exec socat "TCP-LISTEN:${LISTEN_PORT},fork,reuseaddr" "TCP:${TARGET_HOST}:${TARGET_PORT}"
