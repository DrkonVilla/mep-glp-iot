"""Unit tests for Read-Only MQTT LIVE Adapter (Task 2 / Gate G2)."""

import json
from unittest.mock import MagicMock, patch
import pytest

from exposis_twin.gateway.mqtt_adapter import (
    MqttAdapter,
    ALLOWED_OBSERVATION_TOPICS,
)
from exposis_twin.gateway.twin_state import TwinSnapshot


def test_adapter_default_configuration():
    adapter = MqttAdapter()
    assert adapter.host == "127.0.0.1"
    assert adapter.port == 1884
    assert adapter.observed_topics == ALLOWED_OBSERVATION_TOPICS
    assert set(ALLOWED_OBSERVATION_TOPICS) == {
        "glp/+/telemetry",
        "glp/+/status",
        "glp/+/command",
        "glp/+/ack",
    }


def test_adapter_is_read_only_with_no_control_publish_api():
    adapter = MqttAdapter()
    # Invariant: LIVE adapter must NOT expose any control publish method
    forbidden_methods = [
        "publish_command",
        "send_command",
        "publish_control",
        "send_control",
        "set_config",
        "publish_config",
    ]
    for method in forbidden_methods:
        assert not hasattr(adapter, method), f"MqttAdapter should not have {method}"


def test_broker_connected_does_not_imply_device_online():
    on_broker_state = MagicMock()
    adapter = MqttAdapter(on_broker_state=on_broker_state)

    assert adapter.broker_connected is False
    assert adapter.device_online is False

    # Simulate Paho v2 connect callback with success reason_code
    mock_rc = MagicMock()
    mock_rc.is_failure = False

    adapter._on_connect(None, None, None, mock_rc, None)

    assert adapter.broker_connected is True
    assert adapter.device_online is False
    on_broker_state.assert_called_once_with(True)


def test_receives_telemetry_and_notifies_snapshot():
    received_snapshots = []
    adapter = MqttAdapter(on_snapshot=lambda s: received_snapshots.append(s))

    payload = {
        "seq": 10,
        "device_id": "esp32-01",
        "arch_mode": "A2_EDGE",
        "raw_mq2": 800,
        "raw_mq5": 900,
        "baseline_mq2": 800.0,
        "baseline_mq5": 900.0,
        "delta_mq2": 50.0,
        "delta_mq5": 60.0,
    }
    msg = MagicMock()
    msg.topic = "glp/esp32-01/telemetry"
    msg.payload = json.dumps(payload).encode("utf-8")

    adapter._on_message(None, None, msg)

    assert len(received_snapshots) == 1
    snap = received_snapshots[0]
    assert isinstance(snap, TwinSnapshot)
    assert snap.source == "LIVE"
    assert snap.deviceId == "esp32-01"
    assert snap.risk == "NORMAL"
    assert snap.actuation["physicalMitigation"] is None
    assert adapter.device_online is True


def test_observes_status_message():
    adapter = MqttAdapter()
    assert adapter.device_online is False

    msg = MagicMock()
    msg.topic = "glp/esp32-01/status"
    msg.payload = json.dumps({"state": "ONLINE"}).encode("utf-8")

    adapter._on_message(None, None, msg)
    assert adapter.device_online is True

    msg.payload = json.dumps({"state": "OFFLINE"}).encode("utf-8")
    adapter._on_message(None, None, msg)
    assert adapter.device_online is False


def test_observes_a1_command_without_republishing():
    on_command = MagicMock()
    adapter = MqttAdapter(on_command=on_command)

    msg = MagicMock()
    msg.topic = "glp/esp32-01/command"
    msg.payload = json.dumps({"action": "SET_RISK_STATE", "risk": "ALERT"}).encode("utf-8")

    with patch.object(adapter, "_client", MagicMock()) as mock_client:
        adapter._on_message(None, None, msg)
        # Ensure adapter never called publish on its client
        mock_client.publish.assert_not_called()

    on_command.assert_called_once_with("glp/esp32-01/command", {"action": "SET_RISK_STATE", "risk": "ALERT"})


def test_b3_live_stale_telemetry_sets_unobservable_and_not_fresh():
    adapter = MqttAdapter()
    payload = {
        "seq": 1,
        "device_id": "esp32-01",
        "arch_mode": "A2_EDGE",
        "raw_mq2": 800,
        "raw_mq5": 900,
        "baseline_mq2": 800.0,
        "baseline_mq5": 900.0,
        "delta_mq2": 0.0,
        "delta_mq5": 0.0,
    }
    msg = MagicMock()
    msg.topic = "glp/esp32-01/telemetry"
    msg.payload = json.dumps(payload).encode("utf-8")

    adapter._on_message(None, None, msg)
    assert adapter.latest_snapshot is not None
    assert adapter.latest_snapshot.telemetryFresh is True
    assert adapter.latest_snapshot.observability["localStateObservable"] is True

    # Simulate broker remains connected but telemetry stops for 10 seconds (B3)
    adapter.broker_connected = True
    stale_snapshot = adapter.evaluate_freshness(now_monotonic=adapter.latest_snapshot.received_monotonic + 10.0, stale_after_s=5.0)

    assert adapter.broker_connected is True
    assert stale_snapshot.telemetryFresh is False
    assert stale_snapshot.observability["localStateObservable"] is False
    # Sensor values are preserved
    assert stale_snapshot.sensors["mq2"]["raw"] == 800
