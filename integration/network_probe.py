from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class ProbeResult:
    rtt_ms: float | None
    sent: int
    received: int
    loss_pct: float


class ProbeAccumulator:
    def __init__(self) -> None:
        self._sent: dict[int, int] = {}
        self._rtt_ns: dict[int, int] = {}

    def sent(self, seq: int, timestamp_ns: int) -> None:
        if seq in self._sent:
            raise ValueError(f"duplicate sent seq {seq}")
        self._sent[seq] = timestamp_ns

    def ack(self, seq: int, timestamp_ns: int) -> bool:
        if seq not in self._sent or seq in self._rtt_ns:
            return False
        start = self._sent[seq]
        if timestamp_ns < start:
            return False
        self._rtt_ns[seq] = timestamp_ns - start
        return True

    def result(self) -> ProbeResult:
        sent = len(self._sent)
        received = len(self._rtt_ns)
        if sent == 0:
            return ProbeResult(None, 0, 0, 0.0)
        loss_pct = ((sent - received) / sent) * 100.0
        if received == 0:
            return ProbeResult(None, sent, 0, loss_pct)
        mean_ns = sum(self._rtt_ns.values()) / received
        return ProbeResult(mean_ns / 1_000_000.0, sent, received, loss_pct)


def verify_condition(configured: Mapping[str, float], observed: ProbeResult) -> bool:
    if observed.sent <= 0 or observed.received <= 0 or observed.rtt_ms is None:
        return False

    delay_ms = float(configured.get("delay_ms", 0.0))
    min_rtt = configured.get("min_observed_rtt_ms")
    if min_rtt is None:
        # MQTT/TCP can hide packet loss through retransmission. For B2 we therefore
        # require observable latency rather than equality with configured netem values.
        min_rtt = max(0.0, delay_ms * 0.5)
    if observed.rtt_ms < float(min_rtt):
        return False

    max_delivery_loss = float(configured.get("max_delivery_loss_pct", 100.0))
    if observed.loss_pct > max_delivery_loss:
        return False
    return True


def run_mqtt_probe(
    host: str,
    port: int,
    device_id: str,
    count: int = 10,
    per_probe_timeout_s: float = 1.5,
    start_seq: int = 900_000,
) -> ProbeResult:
    if count <= 0:
        raise ValueError("count must be positive")
    try:
        import paho.mqtt.client as mqtt
    except ImportError as exc:
        raise RuntimeError("paho-mqtt==2.1.0 is required") from exc

    accumulator = ProbeAccumulator()
    connected = threading.Event()
    ack_event = threading.Event()
    config_topic = f"glp/{device_id}/config"
    ack_topic = f"glp/{device_id}/ack"

    def on_connect(client, userdata, flags, reason_code, properties=None):
        if not reason_code.is_failure:
            client.subscribe(ack_topic, qos=1)
            connected.set()

    def on_message(client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
        except Exception:
            return
        if payload.get("event") != "ACK" or payload.get("reason") != "PING_RTT":
            return
        try:
            seq = int(payload["seq"])
        except (KeyError, TypeError, ValueError):
            return
        if accumulator.ack(seq, time.monotonic_ns()):
            ack_event.set()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"mep_probe_{int(time.time())}")
    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.connect(host, port, keepalive=10)
        client.loop_start()
        if not connected.wait(4.0):
            raise TimeoutError("MQTT probe could not subscribe to ACK topic")

        for offset in range(count):
            seq = start_seq + offset
            ack_event.clear()
            accumulator.sent(seq, time.monotonic_ns())
            payload = json.dumps({"cmd": "PING_RTT", "seq": seq, "device_id": device_id})
            client.publish(config_topic, payload, qos=1)
            ack_event.wait(per_probe_timeout_s)
        return accumulator.result()
    finally:
        try:
            client.loop_stop()
            client.disconnect()
        except Exception:
            pass
