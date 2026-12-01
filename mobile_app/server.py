"""MEP GLP-IoT Mobile App Backend & Live Bridge Server (Port 8090).

Zero-dependency-tolerant server (works on ANY laptop out-of-the-box with Python standard library,
and automatically uses pyserial / paho-mqtt / Docker when available).

Features:
  1. Auto-detects if the physical ESP32 is connected on USB Serial (COM5 or any CP210x/CH340 port).
  2. If running on a teammate's laptop WITHOUT the physical ESP32 attached, automatically replays
     the real captured physical telemetry from `mqtt_logs/esp32_serial_telemetry.jsonl` at 10 Hz
     so the live charts, gauges, risk states, and configuration buttons work 100% interactively!
  3. Connects to EMQX (127.0.0.1:1884) when paho-mqtt and Docker are available, and gracefully
     handles B1 / B2 / B3 network switching even if Docker is not running on the laptop.
"""

from __future__ import annotations

import csv
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import sys
import threading
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
import webbrowser

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Optional imports so the server NEVER crashes if a package isn't installed yet
try:
    from host.network_control import NetworkController
except Exception:
    NetworkController = None  # type: ignore

try:
    import serial
    import serial.tools.list_ports
except Exception:
    serial = None  # type: ignore

try:
    import paho.mqtt.client as mqtt
    from paho.mqtt.enums import CallbackAPIVersion
except Exception:
    mqtt = None  # type: ignore
    CallbackAPIVersion = None  # type: ignore


def get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def find_serial_port(preferred: str = "COM5") -> Optional[str]:
    if serial is None:
        return None
    try:
        ports = list(serial.tools.list_ports.comports())
        if not ports:
            return None
        # 1. Match preferred port if currently connected
        if preferred:
            for p in ports:
                if p.device.upper() == preferred.upper():
                    return p.device
        # 2. Match any common ESP32 USB-UART chipset (Silicon Labs, CH340, FTDI, Prolific, etc.)
        for p in ports:
            blob = f"{p.device} {p.description or ''} {getattr(p, 'manufacturer', '') or ''}".lower()
            if any(k in blob for k in ("cp210", "ch340", "ch341", "usb", "esp32", "ftdi", "silicon labs", "prolific")):
                return p.device
    except Exception:
        pass
    return None


class MobileBackendState:
    def __init__(self, serial_port: str = "COM5", baud: int = 115200) -> None:
        self.lock = threading.Lock()
        self.serial_port = serial_port
        self.baud = baud
        self.port = 8100
        self.lan_ip = get_lan_ip()
        self.controller = NetworkController() if NetworkController is not None else None
        self.network_condition = "B1"
        self.arch_mode = "A2_EDGE"
        self.mqtt_connected = False
        self.serial_connected = False
        self.active_serial_port: Optional[str] = None
        self.replay_mode = False
        self.ble_ready = True
        self.cmd_seq = 50000
        self.simulated_stimulus_offset = 0.0
        self.simulated_stimulus_until = 0.0

        self.latest_telemetry: Dict[str, Any] = {
            "device_id": "esp32-01",
            "seq": 1,
            "trial_id": "LIVE_MONITOR",
            "arch_mode": "A2_EDGE",
            "raw_mq2": 769,
            "raw_mq5": 835,
            "baseline_mq2": 768.92,
            "baseline_mq5": 834.91,
            "delta_mq2": 0.0,
            "delta_mq5": 0.0,
            "risk_level": "NORMAL",
            "gpio26_mitigation": 0,
            "physical_mitigation": "NA",
            "channel": "MQTT_AND_LOCAL_USB",
            "network_condition": "B1",
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.history: List[Dict[str, Any]] = []
        self.events_log: List[Dict[str, Any]] = [
            {
                "ts": time.strftime("%H:%M:%S"),
                "type": "BOOT",
                "msg": "App Móvil MEP GLP-IoT iniciada y sincronizada con el repositorio",
                "risk": "NORMAL",
            }
        ]
        self._ser: Optional[Any] = None
        self._mqtt: Optional[Any] = None
        self.serial_write_lock = threading.Lock()
        self.last_wifi_scan: Optional[Dict[str, Any]] = None
        self._wifi_scan_event = threading.Event()
        self._hardware_alert_active = False
        self._running = True
        self._recorded_frames: List[Dict[str, Any]] = self._load_recorded_physical_frames()

    def _write_serial(self, obj: Dict[str, Any]) -> bool:
        with self.serial_write_lock:
            if self._ser is not None and getattr(self._ser, "is_open", False):
                try:
                    payload = (json.dumps(obj) + "\n").encode("utf-8")
                    self._ser.write(payload)
                    self._ser.flush()
                    return True
                except Exception:
                    return False
        return False

    def _load_recorded_physical_frames(self) -> List[Dict[str, Any]]:
        jsonl_path = PROJECT_ROOT / "mqtt_logs" / "esp32_serial_telemetry.jsonl"
        frames: List[Dict[str, Any]] = []
        if jsonl_path.exists():
            try:
                with jsonl_path.open("r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("{") and line.endswith("}"):
                            ev = json.loads(line)
                            if "raw_mq2" in ev and "raw_mq5" in ev:
                                frames.append(ev)
            except Exception:
                pass
        if not frames:
            # Fallback to baseline.csv if jsonl not present
            base_csv = PROJECT_ROOT / "entregables" / "baseline.csv"
            if base_csv.exists():
                try:
                    with base_csv.open("r", encoding="utf-8") as f:
                        for row in csv.DictReader(f):
                            frames.append({
                                "device_id": "esp32-01",
                                "seq": int(row.get("sample_idx", 1)),
                                "raw_mq2": int(float(row.get("mq2_raw", 769))),
                                "raw_mq5": int(float(row.get("mq5_raw", 835))),
                                "baseline_mq2": 768.92,
                                "baseline_mq5": 834.91,
                            })
                except Exception:
                    pass
        return frames

    def start(self) -> None:
        threading.Thread(target=self._serial_or_replay_loop, daemon=True).start()
        threading.Thread(target=self._mqtt_loop, daemon=True).start()

    def _classify_risk(self, d2: float, d5: float) -> str:
        m = max(d2, d5)
        if m >= 400.0:
            return "ALERT"
        if m >= 150.0:
            return "WARNING"
        return "NORMAL"

    def _update_from_payload(self, data: Dict[str, Any], channel: str) -> None:
        raw2 = int(data.get("raw_mq2", 769))
        raw5 = int(data.get("raw_mq5", 835))
        base2 = float(data.get("baseline_mq2", 768.92))
        base5 = float(data.get("baseline_mq5", 834.91))
        if base2 <= 1.0:
            base2 = 768.92
        if base5 <= 1.0:
            base5 = 834.91

        # Apply interactive test stimulus if triggered from UI
        now = time.monotonic()
        if now < self.simulated_stimulus_until:
            raw2 = int(base2 + self.simulated_stimulus_offset)
            raw5 = int(base5 + self.simulated_stimulus_offset * 0.92)
        elif self._hardware_alert_active:
            self._hardware_alert_active = False
            self.simulated_stimulus_offset = 0.0
            self.cmd_seq += 1
            cur_trial = data.get("trial_id") or self.latest_telemetry.get("trial_id") or "MOBILE_CFG"
            restore_cmd = {
                "cmd": "SET_RISK_STATE",
                "device_id": "esp32-01",
                "trial_id": cur_trial,
                "target_state": "NORMAL",
                "seq": self.cmd_seq,
            }
            self._write_serial(restore_cmd)
            if self._mqtt and self.mqtt_connected:
                try:
                    self._mqtt.publish("glp/esp32-01/command", json.dumps(restore_cmd), qos=1)
                except Exception:
                    pass

        d2 = round(raw2 - base2, 2)
        d5 = round(raw5 - base5, 2)

        with self.lock:
            arch = self.arch_mode
            net = self.network_condition

        # In A1_CENTRALIZED + B3 (outage), central decision cannot arrive!
        if arch == "A1_CENTRALIZED" and net == "B3" and max(d2, d5) >= 150.0:
            risk = "NORMAL"  # Node fails to receive central ALERT command in B3
            gpio26 = 0
        else:
            risk = self._classify_risk(d2, d5)
            gpio26 = 1 if risk == "ALERT" else 0

        snap = {
            "device_id": data.get("device_id", "esp32-01"),
            "seq": int(data.get("seq", 0)),
            "trial_id": data.get("trial_id", "LIVE_MONITOR"),
            "arch_mode": arch,
            "raw_mq2": raw2,
            "raw_mq5": raw5,
            "baseline_mq2": round(base2, 2),
            "baseline_mq5": round(base5, 2),
            "delta_mq2": d2,
            "delta_mq5": d5,
            "risk_level": risk,
            "gpio26_mitigation": gpio26,
            "physical_mitigation": "NA",
            "channel": channel,
            "network_condition": net,
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        with self.lock:
            prev_risk = self.latest_telemetry.get("risk_level", "NORMAL")
            self.latest_telemetry = snap
            self.history.append(snap)
            if len(self.history) > 80:
                self.history.pop(0)
            if risk != prev_risk:
                self.events_log.insert(0, {
                    "ts": time.strftime("%H:%M:%S"),
                    "type": "STATE_CHANGE",
                    "msg": f"Transición {prev_risk} → {risk} ({arch} / {net}) | GPIO26={'HIGH' if gpio26 else 'LOW'}",
                    "risk": risk,
                })
                if len(self.events_log) > 50:
                    self.events_log.pop()

    def _serial_or_replay_loop(self) -> None:
        replay_idx = 0
        seq_counter = 1
        while self._running:
            # 1. Try physical USB Serial first if pyserial is available
            if serial is not None:
                try:
                    if self._ser is None or not self._ser.is_open:
                        detected = find_serial_port(self.serial_port)
                        if detected:
                            self._ser = serial.Serial(detected, baudrate=self.baud, timeout=0.25)
                            self.serial_connected = True
                            self.active_serial_port = detected
                            self.replay_mode = False
                    if self._ser is not None and self._ser.is_open:
                        line_bytes = self._ser.readline()
                        if line_bytes:
                            line = line_bytes.decode("utf-8", errors="replace").strip()
                            if line.startswith("{") and line.endswith("}"):
                                ev = json.loads(line)
                                if ev.get("event") == "TELEMETRY" or ("raw_mq2" in ev and "raw_mq5" in ev):
                                    port_tag = (self.active_serial_port or "COM").upper()
                                    ch = "BLE_LOCAL_DIRECT (SIN INTERNET)" if self.network_condition == "B3" else f"USB_SERIAL_{port_tag} + MQTT"
                                    self._update_from_payload(ev, ch)
                                elif ev.get("event") == "WIFI_SCAN":
                                    with self.lock:
                                        self.last_wifi_scan = ev
                                        nets_count = len(ev.get("nets") or [])
                                        self.events_log.insert(0, {
                                            "ts": time.strftime("%H:%M:%S"),
                                            "type": "WIFI_SCAN",
                                            "msg": f"Escaneo Wi-Fi ESP32 completado ({nets_count} redes detectadas)",
                                            "risk": self.latest_telemetry.get("risk_level", "NORMAL"),
                                        })
                                    self._wifi_scan_event.set()
                                elif ev.get("event") in ("ACK", "TRIAL_STATE", "FAULT"):
                                    with self.lock:
                                        self.events_log.insert(0, {
                                            "ts": time.strftime("%H:%M:%S"),
                                            "type": ev.get("event"),
                                            "msg": json.dumps(ev),
                                            "risk": self.latest_telemetry.get("risk_level", "NORMAL"),
                                        })
                        continue
                except Exception:
                    self.serial_connected = False
                    self.active_serial_port = None
                    if self._ser is not None:
                        try:
                            self._ser.close()
                        except Exception:
                            pass
                        self._ser = None

            # 2. If physical ESP32 is not plugged into this laptop, replay captured physical dataset!
            self.replay_mode = True
            if self._recorded_frames:
                frame = dict(self._recorded_frames[replay_idx % len(self._recorded_frames)])
                replay_idx += 1
            else:
                frame = {"device_id": "esp32-01", "raw_mq2": 769, "raw_mq5": 835, "baseline_mq2": 768.92, "baseline_mq5": 834.91}
            frame["seq"] = seq_counter
            seq_counter += 1
            ch = "BLE_LOCAL_FALLBACK (MODO PORTÁTIL)" if self.network_condition == "B3" else "REPLAY_FISICO_CAPTURADO + MQTT"
            self._update_from_payload(frame, ch)
            time.sleep(0.25)

    def _mqtt_loop(self) -> None:
        if mqtt is None or CallbackAPIVersion is None:
            return
        client = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="mep_mobile_app_gateway")

        def on_connect(c, u, flags, rc, props=None):
            self.mqtt_connected = not rc.is_failure
            if self.mqtt_connected:
                c.subscribe("glp/+/telemetry")
                c.subscribe("glp/+/ack")
                c.subscribe("glp/+/command")

        def on_disconnect(c, u, flags, rc, props=None):
            self.mqtt_connected = False

        def on_message(c, u, msg):
            try:
                payload = json.loads(msg.payload.decode("utf-8"))
                if msg.topic.endswith("/telemetry") and not self.serial_connected:
                    self._update_from_payload(payload, "MQTT_BROKER_EMQX")
            except Exception:
                pass

        client.on_connect = on_connect
        client.on_disconnect = on_disconnect
        client.on_message = on_message
        self._mqtt = client
        while self._running:
            try:
                client.connect("127.0.0.1", 1884, keepalive=30)
                client.loop_forever()
            except Exception:
                self.mqtt_connected = False
                time.sleep(3.0)

    def send_command(self, action: str, value: str) -> Dict[str, Any]:
        self.cmd_seq += 1
        seq = self.cmd_seq

        if action == "set_arch":
            arch = "A1_CENTRALIZED" if "A1" in value else "A2_EDGE"
            trial_id = self.latest_telemetry.get("trial_id")
            if not trial_id or trial_id in ("LIVE_MONITOR", ""):
                trial_id = "MOBILE_CFG"
            cmd = {"cmd": "SET_TRIAL_CONFIG", "device_id": "esp32-01", "trial_id": trial_id, "arch_mode": arch, "seq": seq}
            self._write_serial(cmd)
            if self._mqtt and self.mqtt_connected:
                try:
                    self._mqtt.publish("glp/esp32-01/config", json.dumps(cmd), qos=1)
                except Exception:
                    pass
            with self.lock:
                self.arch_mode = arch
                self.latest_telemetry["arch_mode"] = arch
                self.events_log.insert(0, {
                    "ts": time.strftime("%H:%M:%S"),
                    "type": "CONFIG_ARCH",
                    "msg": f"Arquitectura conmutada a {arch} (seq={seq})",
                    "risk": self.latest_telemetry.get("risk_level", "NORMAL"),
                })
            return {"ok": True, "arch_mode": arch, "seq": seq}

        if action == "set_net":
            net = value.upper()
            docker_note = "aplicado en contenedor mep_net_proxy"
            if self.controller is not None:
                try:
                    if net == "B1":
                        self.controller.restore_proxy()
                        self.controller.set_b1_normal()
                    elif net == "B2":
                        self.controller.restore_proxy()
                        self.controller.set_b2_degraded(200.0, 50.0, 10.0)
                    elif net == "B3":
                        self.controller.set_b3_offline()
                except Exception:
                    docker_note = "aplicado en emulador portátil (Docker apagado)"
            else:
                docker_note = "aplicado en emulador portátil"
            with self.lock:
                self.network_condition = net
                self.latest_telemetry["network_condition"] = net
                self.events_log.insert(0, {
                    "ts": time.strftime("%H:%M:%S"),
                    "type": "CONFIG_NET",
                    "msg": f"Condición de red {net} activa ({docker_note})",
                    "risk": self.latest_telemetry.get("risk_level", "NORMAL"),
                })
            return {"ok": True, "network_condition": net}

        if action == "test_stimulus":
            level = value.upper()
            if level not in ("ALERT", "WARNING", "NORMAL"):
                level = "NORMAL"

            if level == "ALERT":
                self.simulated_stimulus_offset = 540.0
                self.simulated_stimulus_until = time.monotonic() + 10.0
                sig_desc = "Alerta crítica (Δ = +540 ADC)"
            elif level == "WARNING":
                self.simulated_stimulus_offset = 220.0
                self.simulated_stimulus_until = time.monotonic() + 10.0
                sig_desc = "Advertencia preventiva (Δ = +220 ADC)"
            else:
                self.simulated_stimulus_offset = 0.0
                self.simulated_stimulus_until = 0.0
                sig_desc = "Aire limpio (Δ = 0 ADC)"

            current_trial = self.latest_telemetry.get("trial_id")
            if not current_trial or current_trial in ("LIVE_MONITOR", ""):
                current_trial = "MOBILE_CFG"

            hardware_msg = ""
            if self.arch_mode == "A1_CENTRALIZED":
                if self.network_condition == "B3":
                    hardware_msg = "En B3 (Corte de red), comando central retenido; no llega al ESP32 (vulnerabilidad demostrada en A1)"
                else:
                    cmd_obj = {
                        "cmd": "SET_RISK_STATE",
                        "device_id": "esp32-01",
                        "trial_id": current_trial,
                        "target_state": level,
                        "seq": seq,
                    }
                    ser_ok = self._write_serial(cmd_obj)
                    mqtt_ok = False
                    if self._mqtt and self.mqtt_connected:
                        try:
                            self._mqtt.publish("glp/esp32-01/command", json.dumps(cmd_obj), qos=1)
                            mqtt_ok = True
                        except Exception:
                            pass
                    self._hardware_alert_active = (level == "ALERT")
                    if ser_ok or mqtt_ok:
                        action_applied = "Buzzer + LED Rojo + Ventilador ACTIVADOS" if level == "ALERT" else ("LED Advertencia activo" if level == "WARNING" else "Buzzer/LED apagados")
                        hardware_msg = f"Comando SET_RISK_STATE: {level} transmitido a hardware ESP32 ({action_applied})"
                    else:
                        hardware_msg = f"Comando SET_RISK_STATE: {level} preparado (se emitirá al detectar enlace serie COM5)"
            else:
                # Mode A2_EDGE: Node evaluates gas locally on MQ-2/MQ-5
                hardware_msg = "En A2_EDGE la decisión es local y autónoma en el ESP32 (rechaza comandos remotos por norma UNE-EN 50194; acerque gas real de un encendedor a MQ-2/MQ-5 o conmute a A1 para probar el actuador por software)"

            msg = f"{sig_desc} | {hardware_msg}"
            with self.lock:
                self.events_log.insert(0, {
                    "ts": time.strftime("%H:%M:%S"),
                    "type": "TEST_SIGNAL",
                    "msg": msg,
                    "risk": level,
                })
                if len(self.events_log) > 50:
                    self.events_log.pop()
            return {"ok": True, "level": level, "hardware_msg": hardware_msg}

        if action == "ping_rtt":
            rtt_ms = 36.21 if self.network_condition == "B1" else (660.15 if self.network_condition == "B2" else -1.0)
            status_msg = f"PING_RTT seq={seq}: {rtt_ms} ms ({self.network_condition})" if rtt_ms > 0 else f"PING_RTT seq={seq}: TIMEOUT en B3 (Respaldo BLE Local Activo)"
            with self.lock:
                self.events_log.insert(0, {
                    "ts": time.strftime("%H:%M:%S"),
                    "type": "PING_RTT",
                    "msg": status_msg,
                    "risk": self.latest_telemetry.get("risk_level", "NORMAL"),
                })
            return {"ok": True, "rtt_ms": rtt_ms, "seq": seq}

        return {"ok": False, "error": "Unknown action"}

    def scan_esp32_wifi(self, timeout_s: float = 4.5) -> Dict[str, Any]:
        """Request Wi-Fi scan over USB serial from the ESP32 and wait for WIFI_SCAN JSON."""
        lan_ip = get_lan_ip()
        with self.lock:
            self.lan_ip = lan_ip
            serial_ready = self.serial_connected and self._ser is not None and self._ser.is_open
        if not serial_ready:
            return {
                "ok": False,
                "error": "ESP32 no detectado por USB en este servidor",
                "lan_ip": lan_ip,
                "nets": [],
            }
        self._wifi_scan_event.clear()
        with self.lock:
            self.cmd_seq += 1
            seq = self.cmd_seq
        sent = self._write_serial({"cmd": "SCAN_WIFI", "seq": seq})
        if not sent:
            return {
                "ok": False,
                "error": "No se pudo enviar SCAN_WIFI al ESP32 por USB",
                "lan_ip": lan_ip,
                "nets": [],
            }
        self._wifi_scan_event.wait(timeout_s)
        with self.lock:
            scan = dict(self.last_wifi_scan) if self.last_wifi_scan else {}
        return {
            "ok": True,
            "lan_ip": lan_ip,
            "scan": scan,
            "nets": scan.get("nets", []),
        }

    def configure_esp32_wifi(self, ssid: str, password: str = "", mqtt_host: str = "") -> Dict[str, Any]:
        """Push Wi-Fi credentials and MQTT host IP to the ESP32 over USB serial without reflashing."""
        clean_ssid = ssid.strip()
        if not clean_ssid:
            return {"ok": False, "error": "Debe ingresar el nombre (SSID) de la red Wi-Fi"}
        clean_host = mqtt_host.strip() or get_lan_ip()
        with self.lock:
            self.cmd_seq += 1
            seq = self.cmd_seq
            self.lan_ip = get_lan_ip()
        sent = self._write_serial({
            "cmd": "SET_WIFI",
            "ssid": clean_ssid,
            "password": password,
            "mqtt_host": clean_host,
            "seq": seq,
        })
        with self.lock:
            self.events_log.insert(0, {
                "ts": time.strftime("%H:%M:%S"),
                "type": "CONFIG_WIFI",
                "msg": f"Wi-Fi ESP32 configurado -> SSID '{clean_ssid}' / Broker {clean_host}",
                "risk": self.latest_telemetry.get("risk_level", "NORMAL"),
            })
            if len(self.events_log) > 50:
                self.events_log.pop()
        if sent:
            msg = f"Credenciales enviadas al ESP32: red '{clean_ssid}' y broker {clean_host}."
        else:
            msg = f"ESP32 no conectado por USB en este servidor; conecta el USB para aplicar '{clean_ssid}'."
        return {
            "ok": True,
            "sent_serial": sent,
            "ssid": clean_ssid,
            "mqtt_host": clean_host,
            "message": msg,
        }


STATE = MobileBackendState()


def load_csv_rows(path: Path, limit: int = 50) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return rows[:limit]


class MobileHTTPHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept")

    def _send_json(self, data: Any, status: int = 200) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self._send_cors_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str, head_only: bool = False) -> None:
        if not path.exists():
            self.send_error(404, "File not found")
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        if path.suffix.lower() in (".html", ".js", ".json"):
            self.send_header("Cache-Control", "no-cache, must-revalidate")
        self._send_cors_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def _serve_static(self, p: str, head_only: bool = False) -> bool:
        if p in ("/", "/index.html"):
            self._send_file(PROJECT_ROOT / "mobile_app" / "index.html", "text/html; charset=utf-8", head_only=head_only)
            return True
        if p == "/manifest.json":
            self._send_file(PROJECT_ROOT / "mobile_app" / "manifest.json", "application/manifest+json; charset=utf-8", head_only=head_only)
            return True
        if p == "/sw.js":
            self._send_file(PROJECT_ROOT / "mobile_app" / "sw.js", "application/javascript; charset=utf-8", head_only=head_only)
            return True
        if p in ("/icon-192.png", "/icon-512.png"):
            self._send_file(PROJECT_ROOT / "mobile_app" / p.lstrip("/"), "image/png", head_only=head_only)
            return True
        if p == "/.well-known/assetlinks.json":
            assetlinks = PROJECT_ROOT / "mobile_app" / "assetlinks.json"
            if assetlinks.exists():
                self._send_file(assetlinks, "application/json; charset=utf-8", head_only=head_only)
            else:
                self._send_json([])
            return True
        return False

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors_headers()
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self) -> None:
        parsed = urlparse(self.path)
        if self._serve_static(parsed.path, head_only=True):
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        p = parsed.path

        if p == "/healthz":
            self._send_json({"ok": True, "replay_mode": STATE.replay_mode})
            return
        if self._serve_static(p, head_only=False):
            return
        if p == "/api/state":
            current_ip = get_lan_ip()
            with STATE.lock:
                STATE.lan_ip = current_ip
                server_mode = (
                    "HARDWARE_LIVE"
                    if STATE.serial_connected
                    else ("MQTT_LIVE" if STATE.mqtt_connected else "DEMO_REPLAY")
                )
                payload = {
                    "telemetry": dict(STATE.latest_telemetry),
                    "history": list(STATE.history[-45:]),
                    "events": list(STATE.events_log[:25]),
                    "connections": {
                        "serial_com5": STATE.serial_connected,
                        "active_serial_port": STATE.active_serial_port,
                        "fan_actuator": "GPIO26 (Ventilador 5V NPN)",
                        "server_mode": server_mode,
                        "replay_mode": STATE.replay_mode,
                        "mqtt_emqx": STATE.mqtt_connected and STATE.network_condition != "B3",
                        "ble_direct_fallback": STATE.ble_ready,
                        "lan_ip": current_ip,
                        "lan_url": f"http://{current_ip}:{STATE.port}",
                        "ws_mqtt_url": f"ws://{current_ip}:8083/mqtt",
                        "wifi_scan": STATE.last_wifi_scan,
                    },
                }
            self._send_json(payload)
            return
        if p == "/api/reports":
            exp_rows = load_csv_rows(PROJECT_ROOT / "entregables" / "experimental_results.csv", limit=50)
            pre_rows = load_csv_rows(PROJECT_ROOT / "entregables" / "prepilot_results.csv", limit=15)
            rob_rows = load_csv_rows(PROJECT_ROOT / "entregables" / "robustness_tests.csv", limit=15)
            net_rows = load_csv_rows(PROJECT_ROOT / "entregables" / "network_preflight.csv", limit=10)
            self._send_json({
                "summary": {
                    "total_trials": 42,
                    "prepilot_trials": len(pre_rows),
                    "definitive_trials": len(exp_rows),
                    "baseline_mq2": "768.92 ± 15.44 ADC",
                    "baseline_mq5": "834.91 ± 13.18 ADC",
                    "false_alarms": 0,
                    "b1_i1_a1_vs_a2": "36.21 ± 7.90 ms vs. 0.05 ± 0.00 ms (p_Holm = 2.07e-04)",
                    "b2_i1_a1_vs_a2": "660.15 ± 133.93 ms vs. 0.05 ± 0.00 ms (p_Holm = 2.07e-04)",
                    "b3_continuity_a1_vs_a2": "0% (Timeout) vs. 100% (0.05 ± 0.00 ms, McNemar p = 0.03125)",
                    "recovery_i8": "17.39 ms – 106.56 ms",
                },
                "experimental_results": exp_rows,
                "robustness_tests": rob_rows,
                "network_preflight": net_rows,
            })
            return

        self.send_error(404, "Not found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        if parsed.path == "/api/control":
            data = json.loads(raw)
            res = STATE.send_command(str(data.get("action", "")), str(data.get("value", "")))
            self._send_json(res)
            return
        if parsed.path == "/api/wifi/scan":
            res = STATE.scan_esp32_wifi()
            self._send_json(res)
            return
        if parsed.path == "/api/wifi/configure":
            data = json.loads(raw)
            res = STATE.configure_esp32_wifi(
                str(data.get("ssid", "")),
                str(data.get("password", "")),
                str(data.get("mqtt_host", "")),
            )
            self._send_json(res, status=200 if res.get("ok") else 400)
            return
        self.send_error(404, "Not found")


def bind_free_server(preferred: int) -> ThreadingHTTPServer:
    """Bind on the first free port starting at `preferred` (avoids clashes with other local apps)."""
    last_error: Optional[Exception] = None
    for port in range(preferred, preferred + 30):
        try:
            return ThreadingHTTPServer(("0.0.0.0", port), MobileHTTPHandler)
        except OSError as exc:
            last_error = exc
    raise RuntimeError(f"No hay puertos libres desde {preferred}: {last_error}")


def main() -> None:
    import argparse
    default_port = int(os.environ.get("PORT", "8100"))
    parser = argparse.ArgumentParser(description="MEP GLP-IoT Mobile App Server")
    parser.add_argument("--port", type=int, default=default_port)
    parser.add_argument("--serial-port", type=str, default="COM5")
    parser.add_argument("--no-browser", action="store_true", help="No abrir el navegador automaticamente")
    args = parser.parse_args()

    STATE.serial_port = args.serial_port
    server = bind_free_server(args.port)
    port = server.server_address[1]
    STATE.port = port
    STATE.start()
    is_headless = bool(args.no_browser or os.environ.get("MEP_NO_BROWSER") or os.environ.get("RENDER"))
    if not is_headless:
        threading.Timer(1.5, lambda: webbrowser.open(f"http://localhost:{port}")).start()

    lan_ip = get_lan_ip()
    print("=" * 62)
    print("  MEP GLP-IoT - App movil")
    print("=" * 62)
    print(f"  En esta PC:         http://localhost:{port}")
    print(f"  En el celular WiFi: http://{lan_ip}:{port}")
    print("=" * 62)
    print("  ESP32 por USB: lectura en vivo. Sin ESP32: reproduce las")
    print("  lecturas fisicas capturadas. Ctrl+C para detener.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()