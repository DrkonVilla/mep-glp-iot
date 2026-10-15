from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import uuid


def default_targets() -> dict[str, tuple[str, int]]:
    return {
        "proxy": ("127.0.0.1", 1883),
        "direct": ("127.0.0.1", 1884),
    }


def select_targets(path: str) -> dict[str, tuple[str, int]]:
    targets = default_targets()
    if path == "both":
        return targets
    if path not in targets:
        raise ValueError(f"unknown path: {path}")
    return {path: targets[path]}


def mqtt_roundtrip(host: str, port: int, timeout_s: float = 4.0) -> float:
    try:
        import paho.mqtt.client as mqtt
    except ImportError as exc:
        raise RuntimeError("paho-mqtt==2.1.0 is required; install host/requirements.txt") from exc

    token = uuid.uuid4().hex
    topic = f"mep/smoke/{token}"
    payload = json.dumps({"token": token})
    received = threading.Event()
    connected = threading.Event()
    started_ns = 0
    finished_ns = 0

    def on_connect(client, userdata, flags, reason_code, properties=None):
        if not reason_code.is_failure:
            client.subscribe(topic, qos=1)
            connected.set()

    def on_message(client, userdata, msg):
        nonlocal finished_ns
        try:
            body = json.loads(msg.payload.decode("utf-8"))
        except Exception:
            return
        if body.get("token") == token:
            finished_ns = time.monotonic_ns()
            received.set()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"mep_smoke_{token[:8]}")
    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.connect(host, port, keepalive=10)
        client.loop_start()
        if not connected.wait(timeout_s):
            raise TimeoutError(f"MQTT connect timeout to {host}:{port}")
        started_ns = time.monotonic_ns()
        info = client.publish(topic, payload, qos=1)
        info.wait_for_publish(timeout=timeout_s)
        if not received.wait(timeout_s):
            raise TimeoutError(f"MQTT round-trip timeout to {host}:{port}")
        return (finished_ns - started_ns) / 1_000_000.0
    finally:
        try:
            client.loop_stop()
            client.disconnect()
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MEP MQTT direct/proxy smoke test")
    parser.add_argument("--path", choices=["proxy", "direct", "both"], default="both")
    parser.add_argument("--timeout", type=float, default=4.0)
    args = parser.parse_args(argv)

    failures = 0
    for name, (host, port) in select_targets(args.path).items():
        try:
            rtt = mqtt_roundtrip(host, port, timeout_s=args.timeout)
            print(f"PASS {name}: {host}:{port} MQTT RTT={rtt:.2f} ms")
        except Exception as exc:
            failures += 1
            print(f"FAIL {name}: {host}:{port}: {exc}", file=sys.stderr)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
