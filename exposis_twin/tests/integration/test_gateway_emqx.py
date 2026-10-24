"""Integration test for Twin Gateway and EMQX on port 1884 (Task 9 / Gate G9).

Verifies:
1. Twin Gateway MqttAdapter connects to 127.0.0.1:1884 and observes telemetry.
2. A1 Centralized path evaluates synthetic telemetry for demo-twin-01 and produces command on glp/demo-twin-01/command.
3. Strict namespace isolation: ZERO messages reach or target esp32-01.
"""

import json
import socket
import time
from typing import Any, Dict, List
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
import pytest

from exposis_twin.gateway.mqtt_adapter import MqttAdapter
from exposis_twin.gateway.twin_state import TwinSnapshot


def is_emqx_1884_available() -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.0)
    try:
        s.connect(("127.0.0.1", 1884))
        s.close()
        return True
    except (socket.error, OSError):
        return False


pytestmark = pytest.mark.skipif(
    not is_emqx_1884_available(),
    reason="Docker stack with EMQX on 127.0.0.1:1884 is not running or unreachable"
)


def test_gateway_receives_synthetic_telemetry_via_emqx_1884():
    received_snapshots: List[TwinSnapshot] = []

    adapter = MqttAdapter(
        host="127.0.0.1",
        port=1884,
        client_id="test-adapter-observer",
        on_snapshot=lambda s: received_snapshots.append(s),
    )
    adapter.start()

    # Create temporary publisher client
    pub = mqtt.Client(callback_api_version=CallbackAPIVersion.VERSION2, client_id="test-synth-publisher")
    pub.connect("127.0.0.1", 1884, keepalive=30)
    pub.loop_start()

    try:
        # Wait for adapter connection
        for _ in range(20):
            if adapter.broker_connected:
                break
            time.sleep(0.1)
        assert adapter.broker_connected is True
        time.sleep(0.5)

        payload = {
            "seq": 101,
            "device_id": "demo-twin-01",
            "arch_mode": "A2_EDGE",
            "raw_mq2": 810,
            "raw_mq5": 905,
            "baseline_mq2": 800.0,
            "baseline_mq5": 900.0,
            "delta_mq2": 10.0,
            "delta_mq5": 5.0,
        }
        pub.publish("glp/demo-twin-01/telemetry", json.dumps(payload), qos=1)

        for _ in range(25):
            if received_snapshots:
                break
            time.sleep(0.1)

        assert len(received_snapshots) >= 1
        snap = next((s for s in received_snapshots if s.deviceId == "demo-twin-01"), received_snapshots[-1])
        assert snap.source == "LIVE"
        assert snap.deviceId == "demo-twin-01"
        assert snap.risk == "NORMAL"
        assert snap.actuation["physicalMitigation"] is None
    finally:
        adapter.stop()
        pub.loop_stop()
        pub.disconnect()


def test_a1_decision_service_path_for_demo_twin_01():
    received_commands: List[Dict[str, Any]] = []
    subscribed = False

    observer = mqtt.Client(callback_api_version=CallbackAPIVersion.VERSION2, client_id=f"test-cmd-obs-{time.time()}")

    def on_subscribe(client, userdata, mid, reason_codes, properties=None):
        nonlocal subscribed
        subscribed = True

    def on_message(client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            received_commands.append({"topic": msg.topic, "payload": payload})
        except Exception:
            pass

    observer.on_subscribe = on_subscribe
    observer.on_message = on_message
    observer.connect("127.0.0.1", 1884, keepalive=30)
    observer.subscribe("glp/+/command", qos=1)
    observer.loop_start()

    pub = mqtt.Client(callback_api_version=CallbackAPIVersion.VERSION2, client_id=f"test-a1-pub-{time.time()}")
    pub.connect("127.0.0.1", 1884, keepalive=30)
    pub.loop_start()

    try:
        for _ in range(20):
            if subscribed:
                break
            time.sleep(0.1)

        base_seq = int(time.time() * 1000) % 10000000

        # Step 1: Ensure baseline is NORMAL
        baseline_payload = {
            "seq": base_seq + 1,
            "device_id": "demo-twin-01",
            "arch_mode": "A1_CENTRALIZED",
            "delta_mq2": 10.0,
            "delta_mq5": 10.0,
        }
        pub.publish("glp/demo-twin-01/telemetry", json.dumps(baseline_payload), qos=1)
        time.sleep(0.4)

        # Clear any baseline reset command
        received_commands.clear()

        # Step 2: Send ALERT telemetry (delta >= 400.0)
        alert_payload = {
            "seq": base_seq + 2,
            "device_id": "demo-twin-01",
            "arch_mode": "A1_CENTRALIZED",
            "delta_mq2": 450.0,
            "delta_mq5": 200.0,
        }
        pub.publish("glp/demo-twin-01/telemetry", json.dumps(alert_payload), qos=1)

        for _ in range(30):
            if any(c["payload"].get("target_state") == "ALERT" for c in received_commands):
                break
            time.sleep(0.1)

        # Verify command produced by Decision Service
        alert_cmds = [c for c in received_commands if c["payload"].get("target_state") == "ALERT"]
        assert len(alert_cmds) >= 1
        cmd_record = alert_cmds[-1]
        assert cmd_record["topic"] == "glp/demo-twin-01/command"
        payload = cmd_record["payload"]
        assert payload.get("cmd") == "SET_RISK_STATE"
        assert payload.get("target_state") == "ALERT"
        assert payload.get("device_id") == "demo-twin-01"

        # Invariant: Zero commands for esp32-01
        for record in received_commands:
            assert "esp32-01" not in record["topic"]
            assert record["payload"].get("device_id") != "esp32-01"
    finally:
        observer.loop_stop()
        observer.disconnect()
        pub.loop_stop()
        pub.disconnect()
