from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass
from typing import Optional

from .mep_protocol import ArchitectureMode, COMMAND_QOS, RiskLevel, evaluate_risk, topic_command


@dataclass(frozen=True)
class Telemetry:
    arch_mode: ArchitectureMode
    seq: int
    delta_mq2: float
    delta_mq5: float
    trial_id: str | None = None


@dataclass(frozen=True)
class Command:
    target_state: RiskLevel
    seq: int
    device_id: str
    trial_id: str | None = None

    def as_payload(self) -> dict[str, object]:
        return {
            "cmd": "SET_RISK_STATE",
            "target_state": self.target_state.value,
            "seq": self.seq,
            "device_id": self.device_id,
            "trial_id": self.trial_id,
        }


def _parse_arch_mode(value: object) -> Optional[ArchitectureMode]:
    aliases = {
        "A1": ArchitectureMode.A1_CENTRALIZED,
        "A1_CENTRALIZED": ArchitectureMode.A1_CENTRALIZED,
        "A2": ArchitectureMode.A2_EDGE,
        "A2_EDGE": ArchitectureMode.A2_EDGE,
    }
    return aliases.get(value) if isinstance(value, str) else None


def parse_telemetry(payload: bytes) -> Telemetry | None:
    try:
        data = json.loads(payload.decode("utf-8"))
        mode = _parse_arch_mode(data.get("arch_mode"))
        seq = data.get("seq")
        d2 = data.get("delta_mq2")
        d5 = data.get("delta_mq5")
        trial_id = data.get("trial_id")
        if mode is None or not isinstance(seq, int) or isinstance(seq, bool):
            return None
        if trial_id is not None and not isinstance(trial_id, str):
            return None
        if d2 is None or d5 is None:
            return None
        d2 = float(d2)
        d5 = float(d5)
        if not (math.isfinite(d2) and math.isfinite(d5)):
            return None
        return Telemetry(mode, seq, d2, d5, trial_id)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError, AttributeError):
        return None


class DecisionEngine:
    def __init__(self) -> None:
        self._last_state: dict[str, RiskLevel] = {}
        self._last_seq: dict[str, int] = {}

    def handle(self, device_id: str, telemetry: Telemetry | None) -> Command | None:
        if telemetry is None or telemetry.arch_mode is not ArchitectureMode.A1_CENTRALIZED:
            return None
        last_seq = self._last_seq.get(device_id)
        if last_seq is not None and telemetry.seq <= last_seq:
            return None
        self._last_seq[device_id] = telemetry.seq

        new_state = evaluate_risk(telemetry.delta_mq2, telemetry.delta_mq5)
        prev_state = self._last_state.get(device_id, RiskLevel.NORMAL)
        self._last_state[device_id] = new_state
        if new_state is prev_state:
            return None
        return Command(new_state, telemetry.seq, device_id, telemetry.trial_id)


def main() -> None:
    import paho.mqtt.client as mqtt

    broker_host = os.getenv("MQTT_HOST", "emqx")
    broker_port = int(os.getenv("MQTT_PORT", "1883"))
    engine = DecisionEngine()

    def on_connect(client, userdata, flags, reason_code, properties=None):
        client.subscribe("glp/+/telemetry", qos=0)

    def on_message(client, userdata, msg):
        parts = msg.topic.split("/")
        if len(parts) != 3 or parts[0] != "glp" or parts[2] != "telemetry":
            return
        telemetry = parse_telemetry(msg.payload)
        cmd = engine.handle(parts[1], telemetry)
        if cmd is not None:
            client.publish(topic_command(parts[1]), json.dumps(cmd.as_payload()), qos=COMMAND_QOS)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="mep_a1_decision_service")
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(broker_host, broker_port, keepalive=30)
    client.loop_forever()


if __name__ == "__main__":
    main()
