"""USB Serial to MQTT Bridge for EXPOSIS 2026 Live Hardware Telemetry.

Connects directly to the physical ESP32 via USB Serial (e.g. COM5),
reads real-time sensor measurements (MQ-2, MQ-5, deltas, risk level),
and publishes them to the EMQX MQTT broker on port 1884 (observer port)
under topic `glp/esp32-01/telemetry` and `glp/esp32-01/status`.

Enables the EXPOSIS Digital Twin (http://localhost:5173) to operate in
LIVE mode (● LIVE — ESP32-01 HARDWARE REAL) over a direct USB cable,
independent of Wi-Fi router connectivity.

Usage:
    python scripts/usb_serial_bridge.py [--port COM5] [--baud 115200] [--mqtt-port 1884]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from typing import Optional

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    print("[-] pyserial not found. Install with: pip install pyserial")
    sys.exit(1)

try:
    import paho.mqtt.client as mqtt
    from paho.mqtt.enums import CallbackAPIVersion
except ImportError:
    print("[-] paho-mqtt not found. Install with: pip install paho-mqtt")
    sys.exit(1)


def find_esp32_port() -> Optional[str]:
    """Auto-detect connected ESP32 serial port (CP210x, CH340, FTDI, USB-UART)."""
    ports = list(serial.tools.list_ports.comports())
    keywords = ["cp210", "ch340", "silicon labs", "usb-to-uart", "usb serial", "uart", "esp32"]
    for p in ports:
        desc = (p.description or "").lower()
        mfg = (p.manufacturer or "").lower()
        for kw in keywords:
            if kw in desc or kw in mfg:
                return p.device
    # Fallback to COM5 if present
    for p in ports:
        if p.device.upper() == "COM5":
            return "COM5"
    if ports:
        return ports[0].device
    return None


class UsbMqttBridge:
    def __init__(
        self,
        port: str,
        baud: int = 115200,
        mqtt_host: str = "127.0.0.1",
        mqtt_port: int = 1884,
        device_id: str = "esp32-01",
    ) -> None:
        self.port = port
        self.baud = baud
        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port
        self.device_id = device_id

        self.telemetry_topic = f"glp/{self.device_id}/telemetry"
        self.status_topic = f"glp/{self.device_id}/status"
        self.command_topic = f"glp/{self.device_id}/command"

        self.ser: Optional[serial.Serial] = None
        self.mqtt_client: Optional[mqtt.Client] = None
        self.running: bool = False
        self.msg_count: int = 0

    def connect_mqtt(self) -> bool:
        """Connect to EMQX MQTT broker on port 1884."""
        print(f"[*] Conectando al broker MQTT EMQX en {self.mqtt_host}:{self.mqtt_port}...")
        self.mqtt_client = mqtt.Client(
            callback_api_version=CallbackAPIVersion.VERSION2,
            client_id="usb-serial-telemetry-bridge",
        )
        self.mqtt_client.on_connect = self._on_mqtt_connect
        self.mqtt_client.on_message = self._on_mqtt_message

        try:
            self.mqtt_client.connect(self.mqtt_host, self.mqtt_port, keepalive=30)
            self.mqtt_client.loop_start()
            # Wait briefly for connection
            for _ in range(20):
                if getattr(self, "_mqtt_connected", False):
                    break
                time.sleep(0.1)
            print(f"[OK] Conectado a EMQX ({self.mqtt_host}:{self.mqtt_port})")
            return True
        except Exception as exc:
            print(f"[-] Error conectando a EMQX ({self.mqtt_host}:{self.mqtt_port}): {exc}")
            return False

    def _on_mqtt_connect(self, client, userdata, flags, reason_code, properties=None):
        if not reason_code.is_failure:
            self._mqtt_connected = True
            # Publish online status
            status_payload = json.dumps({"online": True, "transport": "USB_SERIAL", "device_id": self.device_id})
            client.publish(self.status_topic, status_payload, qos=1, retain=True)
            client.subscribe(self.command_topic, qos=1)
        else:
            self._mqtt_connected = False
            print(f"[-] Fallo conexion MQTT: reason_code={reason_code}")

    def _on_mqtt_message(self, client, userdata, msg):
        topic = str(msg.topic)
        payload = msg.payload.decode("utf-8", errors="replace")
        print(f"  [MQTT CMD <- {topic}] {payload}")

    def open_serial(self) -> bool:
        """Open the serial port to the ESP32."""
        print(f"[*] Abriendo puerto serial {self.port} a {self.baud} baudios...")
        try:
            self.ser = serial.Serial(self.port, baudrate=self.baud, timeout=1.0)
            print(f"[OK] Puerto serial {self.port} abierto correctamente.")
            return True
        except Exception as exc:
            print(f"[-] No se pudo abrir {self.port}: {exc}")
            return False

    def run(self) -> None:
        """Main loop: read serial JSON lines and publish to MQTT."""
        if not self.open_serial() or not self.connect_mqtt():
            return

        self.running = True
        print("=" * 68)
        print(f"  PUENTE TELEMETRIA USB ACTIVO: ESP32 ({self.port}) -> EMQX ({self.mqtt_port})")
        print(f"  Topico telemetria: {self.telemetry_topic}")
        print(f"  Topico estado:     {self.status_topic}")
        print(f"  Gemelo Digital:    http://localhost:5173  (Activar 'LIVE')")
        print("  Presione Ctrl+C para detener el puente.")
        print("=" * 68)

        last_print_time = 0.0

        try:
            while self.running:
                line_bytes = self.ser.readline()
                if not line_bytes:
                    continue

                line = line_bytes.decode("utf-8", errors="replace").strip()
                if not line:
                    continue

                # Filter structured JSON messages
                if line.startswith("{") and line.endswith("}"):
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    event_type = data.get("event")

                    # Telemetry frame
                    if event_type == "TELEMETRY" or ("raw_mq2" in data and "device_id" in data):
                        # Clean payload for EMQX / Twin normalizer
                        clean_payload = {
                            "device_id": data.get("device_id", self.device_id),
                            "seq": data.get("seq", self.msg_count + 1),
                            "trial_id": data.get("trial_id", "LIVE_USB"),
                            "arch_mode": data.get("arch_mode", "A2_EDGE"),
                            "raw_mq2": data.get("raw_mq2", 0),
                            "raw_mq5": data.get("raw_mq5", 0),
                            "baseline_mq2": data.get("baseline_mq2", 0.0),
                            "baseline_mq5": data.get("baseline_mq5", 0.0),
                            "delta_mq2": data.get("delta_mq2", 0.0),
                            "delta_mq5": data.get("delta_mq5", 0.0),
                        }
                        payload_str = json.dumps(clean_payload)
                        self.mqtt_client.publish(self.telemetry_topic, payload_str, qos=0)
                        self.msg_count += 1

                        # Periodic console telemetry display (max ~4/sec to keep terminal readable)
                        now = time.time()
                        if now - last_print_time >= 0.25:
                            last_print_time = now
                            r2 = clean_payload["raw_mq2"]
                            r5 = clean_payload["raw_mq5"]
                            d2 = clean_payload["delta_mq2"]
                            d5 = clean_payload["delta_mq5"]
                            max_d = max(d2, d5)
                            if max_d >= 400.0:
                                risk = "ALERT! [VENTILADOR ACTIVO]"
                            elif max_d >= 150.0:
                                risk = "WARNING"
                            else:
                                risk = "NORMAL"

                            sys.stdout.write(
                                f"\r[USB LIVE #{self.msg_count:05d}] MQ2: {r2:4d} (d={d2:+5.1f}) | "
                                f"MQ5: {r5:4d} (d={d5:+5.1f}) | Riesgo: {risk:<26} -> EMQX OK"
                            )
                            sys.stdout.flush()

                    elif event_type == "TRIAL_STATE":
                        fsm = data.get("fsm_state", "")
                        risk = data.get("risk_level", "")
                        print(f"\n[ESP32 FSM] Estado: {fsm:<15} | Nivel Riesgo: {risk}")

                    elif event_type in ("BOOT", "BASELINE"):
                        status = data.get("status", "")
                        print(f"\n[ESP32 INICIO] Evento: {event_type} - {status}")

                    elif event_type == "ACK":
                        print(f"\n[ESP32 ACK] seq={data.get('seq')} status={data.get('status')} reason={data.get('reason')}")

                elif "NO_AP_FOUND" not in line:
                    # Ignore repetitive WiFi search lines, display other firmware prints
                    pass

        except KeyboardInterrupt:
            print("\n[*] Deteniendo puente USB -> MQTT...")
        finally:
            self.stop()

    def stop(self) -> None:
        """Cleanup serial and MQTT."""
        self.running = False
        if self.mqtt_client:
            try:
                # Mark offline
                self.mqtt_client.publish(
                    self.status_topic,
                    json.dumps({"online": False, "transport": "USB_SERIAL", "device_id": self.device_id}),
                    qos=1,
                    retain=True,
                )
                self.mqtt_client.loop_stop()
                self.mqtt_client.disconnect()
            except Exception:
                pass
        if self.ser and self.ser.is_open:
            try:
                self.ser.close()
            except Exception:
                pass
        print("[OK] Puente cerrado.")


def main():
    parser = argparse.ArgumentParser(description="EXPOSIS 2026 USB Serial to MQTT Bridge")
    parser.add_argument("--port", type=str, default=None, help="Puerto serial COM (ej. COM5). Auto-detectado si no se indica.")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate (defecto: 115200)")
    parser.add_argument("--mqtt-host", type=str, default="127.0.0.1", help="Host broker MQTT (defecto: 127.0.0.1)")
    parser.add_argument("--mqtt-port", type=int, default=1884, help="Puerto observador EMQX (defecto: 1884)")
    parser.add_argument("--device-id", type=str, default="esp32-01", help="ID de dispositivo (defecto: esp32-01)")
    args = parser.parse_args()

    port = args.port
    if not port:
        port = find_esp32_port()
        if not port:
            print("[-] No se detecto ningun puerto serial ESP32 conectado.")
            print("    Asegurese de conectar el ESP32 por USB y especifique: --port COM5")
            sys.exit(1)
        print(f"[*] Puerto detectado automaticamente: {port}")

    bridge = UsbMqttBridge(
        port=port,
        baud=args.baud,
        mqtt_host=args.mqtt_host,
        mqtt_port=args.mqtt_port,
        device_id=args.device_id,
    )
    bridge.run()


if __name__ == "__main__":
    main()
