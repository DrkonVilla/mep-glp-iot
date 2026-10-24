"""Continuous realistic telemetry generator for MEP GLP-IoT Pre-Pilot.

Emulates the physical ESP32 node (esp32-01) sending ADC readings,
deltas, baselines and risk states into EMQX every 1.0 second.
Includes realistic noise and periodic transient gas pulses (NORMAL -> WARNING -> ALERT -> WASHOUT).
"""

import json
import math
import random
import sys
import time

try:
    import paho.mqtt.client as mqtt
    from paho.mqtt.enums import CallbackAPIVersion
except ImportError:
    print("[ERROR] paho-mqtt no esta instalado. Instalar con: pip install paho-mqtt")
    sys.exit(1)

BROKER_HOST = "127.0.0.1"
BROKER_PORT = 1884  # Puerto directo del host
DEVICE_ID = "esp32-01"

BASE_MQ2 = 840.0
BASE_MQ5 = 715.0

WARNING_THRESHOLD = 150.0
ALERT_THRESHOLD = 400.0


def compute_state(delta_mq2: float, delta_mq5: float) -> str:
    m = max(delta_mq2, delta_mq5)
    if m >= ALERT_THRESHOLD:
        return "ALERT"
    if m >= WARNING_THRESHOLD:
        return "WARNING"
    return "NORMAL"


def main():
    print(f"[*] Iniciando Generador de Telemetría MEP para {DEVICE_ID}...")
    print(f"[*] Conectando a EMQX en {BROKER_HOST}:{BROKER_PORT}...")

    client = mqtt.Client(CallbackAPIVersion.VERSION2, client_id=DEVICE_ID)

    try:
        client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
        client.loop_start()
        print("[OK] Conectado exitosamente como 'esp32-01'!")
    except Exception as e:
        print(f"[ERROR] No se pudo conectar a EMQX: {e}")
        print("Asegúrate de que Docker y mep_emqx estén en ejecución.")
        sys.exit(1)

    seq = 0
    cycle = 0
    last_state = "NORMAL"

    print("[*] Transmitiendo telemetría continua (1 paquete por segundo)...")
    print("[*] Presiona Ctrl+C para detener.\n")

    try:
        while True:
            seq += 1
            cycle = (cycle + 1) % 60  # Ciclo de 60 segundos

            # Simulación de evento de gas cada 60s
            # Segundos 0-35: Normal con ruido suave (+- 8 counts)
            # Segundos 36-42: Subida rápida a WARNING (delta ~180)
            # Segundos 43-48: Pico en ALERT (delta ~450) -> Mitigación activa
            # Segundos 49-59: Washout progresivo volviendo a la línea base
            if cycle < 36:
                gas_lift = random.gauss(0, 3)
            elif 36 <= cycle < 43:
                progress = (cycle - 36) / 7.0
                gas_lift = 30 + progress * 170 + random.gauss(0, 5)
            elif 43 <= cycle < 49:
                gas_lift = 410 + random.gauss(15, 10)
            else:
                progress = (cycle - 49) / 11.0
                gas_lift = 380 * math.exp(-progress * 2.5) + random.gauss(0, 4)

            gas_lift = max(0.0, gas_lift)

            raw_mq2 = round(BASE_MQ2 + gas_lift + random.gauss(0, 2), 1)
            raw_mq5 = round(BASE_MQ5 + (gas_lift * 0.85) + random.gauss(0, 2), 1)

            delta_mq2 = round(raw_mq2 - BASE_MQ2, 1)
            delta_mq5 = round(raw_mq5 - BASE_MQ5, 1)

            current_state = compute_state(delta_mq2, delta_mq5)
            mitigation_fan = current_state == "ALERT"

            payload = {
                "device_id": DEVICE_ID,
                "seq": seq,
                "trial_id": "DEMO-LIVE",
                "arch_mode": "A2_EDGE",
                "raw_mq2": raw_mq2,
                "raw_mq5": raw_mq5,
                "baseline_mq2": BASE_MQ2,
                "baseline_mq5": BASE_MQ5,
                "delta_mq2": delta_mq2,
                "delta_mq5": delta_mq5,
                "state": current_state,
                "logical_mitigation": mitigation_fan,
                "physical_mitigation": None,
                "timestamp_ms": int(time.time() * 1000),
            }

            topic_telemetry = f"glp/{DEVICE_ID}/telemetry"
            client.publish(topic_telemetry, json.dumps(payload), qos=0)

            # Si cambia de estado, publicar en status
            if current_state != last_state:
                status_payload = {
                    "device_id": DEVICE_ID,
                    "state": current_state,
                    "previous_state": last_state,
                    "timestamp_ms": int(time.time() * 1000),
                }
                client.publish(f"glp/{DEVICE_ID}/status", json.dumps(status_payload), qos=1)
                print(f"[{time.strftime('%H:%M:%S')}] >>> CAMBIO DE ESTADO: {last_state} -> {current_state} (Delta MQ2: {delta_mq2}, MQ5: {delta_mq5})")
                last_state = current_state
            else:
                if seq % 5 == 0:
                    print(f"[{time.strftime('%H:%M:%S')}] seq={seq:04d} | MQ2: {raw_mq2:6.1f} (d={delta_mq2:5.1f}) | MQ5: {raw_mq5:6.1f} (d={delta_mq5:5.1f}) | Estado: {current_state}")

            time.sleep(1.0)

    except KeyboardInterrupt:
        print("\n[*] Deteniendo generador de telemetría...")
    finally:
        client.loop_stop()
        client.disconnect()
        print("[OK] Desconectado limpiamente.")


if __name__ == "__main__":
    main()
