"""Read-Only MQTT Adapter for EXPOSIS 2026 Digital Twin (LIVE Observation).

Strict Invariants:
- Port 1884 (direct EMQX control port), never 1883 (experimental proxy).
- Strictly read-only observer: NO control commands published to glp/esp32-01/*.
- Subscribes exclusively to:
  glp/+/telemetry
  glp/+/status
  glp/+/command
  glp/+/ack
- Uses Paho MQTT v2 CallbackAPIVersion.VERSION2 and reason_code.is_failure.
- B3 LIVE observation: If telemetry stops, telemetryFresh=False and localStateObservable=False.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable, Dict, List, Optional

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from exposis_twin.gateway.twin_state import DomainValidationError, TwinSnapshot, normalize_telemetry

logger = logging.getLogger(__name__)

ALLOWED_OBSERVATION_TOPICS: List[str] = [
    "glp/+/telemetry",
    "glp/+/status",
    "glp/+/command",
    "glp/+/ack",
]


class MqttAdapter:
    """Read-only MQTT adapter connected to EMQX for passive state observation."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 1884,
        client_id: str = "exposis-twin-gateway",
        on_snapshot: Optional[Callable[[TwinSnapshot], None]] = None,
        on_broker_state: Optional[Callable[[bool], None]] = None,
        on_command: Optional[Callable[[str, Dict[str, Any]], None]] = None,
        on_ack: Optional[Callable[[str, Dict[str, Any]], None]] = None,
    ) -> None:
        self.host = host
        self.port = port
        self.client_id = client_id
        self.observed_topics = list(ALLOWED_OBSERVATION_TOPICS)

        self.on_snapshot = on_snapshot
        self.on_broker_state = on_broker_state
        self.on_command = on_command
        self.on_ack = on_ack

        self.broker_connected: bool = False
        self.device_online: bool = False
        self.latest_snapshot: Optional[TwinSnapshot] = None

        self._client: Optional[mqtt.Client] = None

    def start(self) -> None:
        """Initialize Paho client with VERSION2 and begin background network loop."""
        self._client = mqtt.Client(
            callback_api_version=CallbackAPIVersion.VERSION2,
            client_id=self.client_id,
        )
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message

        try:
            self._client.connect(self.host, self.port, keepalive=60)
            self._client.loop_start()
            logger.info("MqttAdapter loop started on %s:%d", self.host, self.port)
        except Exception as e:
            logger.error("Failed to connect MqttAdapter to %s:%d: %s", self.host, self.port, e)
            self.broker_connected = False
            if self.on_broker_state:
                self.on_broker_state(False)

    def stop(self) -> None:
        """Stop network loop and disconnect gracefully."""
        if self._client:
            self._client.loop_stop()
            self._client.disconnect()
            self._client = None
        self.broker_connected = False
        if self.on_broker_state:
            self.on_broker_state(False)

    def evaluate_freshness(
        self, now_monotonic: float, stale_after_s: float = 5.0
    ) -> Optional[TwinSnapshot]:
        """Update freshness on the latest observed snapshot and return it."""
        if self.latest_snapshot is not None:
            self.latest_snapshot = self.latest_snapshot.with_freshness(
                now_monotonic=now_monotonic,
                stale_after_s=stale_after_s,
            )
            return self.latest_snapshot
        return None

    # Internal MQTT Callbacks
    def _on_connect(
        self,
        client: Optional[mqtt.Client],
        userdata: Any,
        flags: Any,
        reason_code: Any,
        properties: Any = None,
    ) -> None:
        if not reason_code.is_failure:
            self.broker_connected = True
            logger.info("Connected to MQTT broker at %s:%d", self.host, self.port)
            if client:
                for topic in self.observed_topics:
                    client.subscribe(topic)
                    logger.debug("Subscribed to %s", topic)
        else:
            self.broker_connected = False
            logger.warning("Failed to connect to MQTT broker: reason_code=%s", reason_code)

        if self.on_broker_state:
            self.on_broker_state(self.broker_connected)

    def _on_disconnect(
        self,
        client: Optional[mqtt.Client],
        userdata: Any,
        disconnect_flags: Any,
        reason_code: Any,
        properties: Any = None,
    ) -> None:
        self.broker_connected = False
        logger.info("Disconnected from MQTT broker: reason_code=%s", reason_code)
        if self.on_broker_state:
            self.on_broker_state(False)

    def _on_message(
        self,
        client: Optional[mqtt.Client],
        userdata: Any,
        msg: Any,
    ) -> None:
        topic = str(msg.topic)
        try:
            payload_str = msg.payload.decode("utf-8")
            payload = json.loads(payload_str)
        except Exception as e:
            logger.warning("Failed to decode JSON from topic %s: %s", topic, e)
            return

        parts = topic.split("/")
        if len(parts) != 3 or parts[0] != "glp":
            return

        device_id = parts[1]
        topic_type = parts[2]

        if topic_type == "telemetry":
            try:
                snapshot = normalize_telemetry(payload, source="LIVE", received_monotonic=time.monotonic())
                self.latest_snapshot = snapshot
                self.device_online = True
                if self.on_snapshot:
                    self.on_snapshot(snapshot)
            except DomainValidationError as e:
                logger.warning("Invalid telemetry payload received on %s: %s", topic, e)
        elif topic_type == "status":
            state = str(payload.get("state", "")).upper()
            self.device_online = (state == "ONLINE")
        elif topic_type == "command":
            if self.on_command:
                self.on_command(topic, payload)
        elif topic_type == "ack":
            if self.on_ack:
                self.on_ack(topic, payload)
