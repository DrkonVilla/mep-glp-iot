"""Twin Gateway Composition Root for EXPOSIS 2026.

Integrates:
- MqttAdapter for LIVE observation on EMQX:1884 (read-only)
- TwinSimulator for deterministic SIMULATION mode (demo-twin-01)
- TwinWebSocketServer for broadcasting JSON snapshots to frontend (React/Three.js)

Enforces strict safety invariants:
- Reject control commands in LIVE mode.
- Never publish control commands towards esp32-01.
- In LIVE mode, evaluate telemetry freshness and degrade to unobservable if telemetry stops (B3).
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, Optional

from exposis_twin.gateway.mqtt_adapter import MqttAdapter
from exposis_twin.gateway.simulator import TwinSimulator
from exposis_twin.gateway.twin_state import TwinSnapshot
from exposis_twin.gateway.ws_server import TwinWebSocketServer

logger = logging.getLogger(__name__)


class TwinGateway:
    """Composition root coordinating MQTT observer, simulator, and WebSocket server."""

    def __init__(
        self,
        mode: str = "SIMULATION",
        host: str = "127.0.0.1",
        ws_port: int = 8765,
        mqtt_port: int = 1884,
    ) -> None:
        self.mode = mode
        self.host = host
        self.ws_port = ws_port
        self.mqtt_port = mqtt_port

        self.ws_server = TwinWebSocketServer(
            host=self.host,
            port=self.ws_port,
            on_client_message=self._handle_client_message,
        )
        self.simulator = TwinSimulator()
        self.mqtt_adapter = MqttAdapter(
            host=self.host,
            port=self.mqtt_port,
            on_snapshot=self._on_live_snapshot,
            on_broker_state=self._on_live_broker_state,
        )

        self.latest_snapshot: Optional[TwinSnapshot] = None
        self._ticker_task: Optional[asyncio.Task] = None
        self._auto_demo_task: Optional[asyncio.Task] = None
        self._is_running: bool = False

    async def start(self) -> None:
        """Start WebSocket server, MQTT adapter, and background ticker loop."""
        self._is_running = True
        await self.ws_server.start()

        if self.mode == "LIVE":
            self.mqtt_adapter.start()
        else:
            self.latest_snapshot = self.simulator.snapshot()

        self._ticker_task = asyncio.create_task(self._ticker_loop())
        logger.info("TwinGateway started in %s mode", self.mode)

    async def stop(self) -> None:
        """Stop all network adapters, tasks, and servers gracefully."""
        self._is_running = False
        if self._ticker_task:
            self._ticker_task.cancel()
            self._ticker_task = None

        if self._auto_demo_task:
            self._auto_demo_task.cancel()
            self._auto_demo_task = None

        self.mqtt_adapter.stop()
        await self.ws_server.stop()
        logger.info("TwinGateway stopped")

    def check_and_update_freshness(
        self, now_monotonic: float, stale_after_s: float = 5.0
    ) -> Optional[TwinSnapshot]:
        """Update freshness evaluation on current snapshot."""
        if self.latest_snapshot is not None:
            self.latest_snapshot = self.latest_snapshot.with_freshness(
                now_monotonic=now_monotonic,
                stale_after_s=stale_after_s,
            )
            return self.latest_snapshot
        return None

    def _on_live_snapshot(self, snapshot: TwinSnapshot) -> None:
        """Callback from MqttAdapter when fresh LIVE telemetry is received."""
        if self.mode == "LIVE":
            self.latest_snapshot = snapshot

    def _on_live_broker_state(self, connected: bool) -> None:
        """Callback from MqttAdapter when broker connectivity status changes."""
        if self.latest_snapshot is not None and self.mode == "LIVE":
            # Update broker connected field on latest snapshot
            self.latest_snapshot.brokerConnected = connected

    async def _ticker_loop(self) -> None:
        """Periodic background ticker checking freshness and broadcasting state."""
        while self._is_running:
            try:
                now = time.monotonic()
                if self.mode == "LIVE":
                    self.check_and_update_freshness(now_monotonic=now, stale_after_s=5.0)

                if self.latest_snapshot:
                    await self.ws_server.broadcast(self.latest_snapshot)
                await asyncio.sleep(0.5)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in TwinGateway ticker loop: %s", e)
                await asyncio.sleep(1.0)

    async def _run_auto_demo(self) -> None:
        """Execute automated demo sequence and broadcast snapshots."""
        try:
            async for snapshot in self.simulator.run_auto_demo(step_delay_s=5.0):
                self.latest_snapshot = snapshot
                await self.ws_server.broadcast(snapshot)
        except asyncio.CancelledError:
            logger.info("Auto demo sequence cancelled")
        except Exception as e:
            logger.error("Error during auto demo execution: %s", e)

    async def _handle_client_message(self, websocket: Any, data: Dict[str, Any]) -> None:
        """Handle incoming WebSocket control messages from the UI."""
        msg_type = data.get("type")
        if msg_type != "control":
            return

        action = data.get("action")
        value = data.get("value")

        if self.mode == "LIVE":
            # Safety Invariant: Any synthetic scenario or control command is strictly prohibited in LIVE mode
            if action in ["setScenario", "setRisk", "setSensors", "startDemo"]:
                await self.ws_server.send_to(
                    websocket,
                    {
                        "type": "error",
                        "message": "Control commands altering sensor readings or risk prohibited in LIVE mode",
                    },
                )
                return
            elif action == "setMode":
                if value in ["LIVE", "SIMULATION"]:
                    self.mode = value
                    if self.mode == "SIMULATION":
                        self.mqtt_adapter.stop()
                        self.latest_snapshot = self.simulator.snapshot()
                        await self.ws_server.broadcast(self.latest_snapshot)
                    else:
                        self.mqtt_adapter.start()
            else:
                await self.ws_server.send_to(
                    websocket,
                    {"type": "error", "message": f"Action {action} rejected in LIVE mode"},
                )
                return
        else:
            # SIMULATION mode
            if action == "setScenario":
                self.simulator.set_scenario(str(value))
                snap = self.simulator.snapshot()
                self.latest_snapshot = snap
                await self.ws_server.broadcast(snap)
            elif action == "setNetwork":
                self.simulator.set_network(str(value))
                snap = self.simulator.snapshot()
                self.latest_snapshot = snap
                await self.ws_server.broadcast(snap)
            elif action == "setArchitecture":
                self.simulator.set_architecture(str(value))
                snap = self.simulator.snapshot()
                self.latest_snapshot = snap
                await self.ws_server.broadcast(snap)
            elif action == "startDemo":
                if self._auto_demo_task is None or self._auto_demo_task.done():
                    self._auto_demo_task = asyncio.create_task(self._run_auto_demo())
            elif action == "stopDemo":
                if self._auto_demo_task and not self._auto_demo_task.done():
                    self._auto_demo_task.cancel()
                    self._auto_demo_task = None
            elif action == "setMode":
                if value in ["LIVE", "SIMULATION"]:
                    self.mode = value
                    if self.mode == "LIVE":
                        self.mqtt_adapter.start()
            elif action == "reset":
                if self._auto_demo_task and not self._auto_demo_task.done():
                    self._auto_demo_task.cancel()
                    self._auto_demo_task = None
                self.simulator.set_scenario("NORMAL")
                self.simulator.set_network("B1")
                self.simulator.set_architecture("A2_EDGE")
                snap = self.simulator.snapshot()
                self.latest_snapshot = snap
                await self.ws_server.broadcast(snap)


async def async_main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="EXPOSIS 2026 Twin Gateway")
    parser.add_argument("--mode", choices=["SIMULATION", "LIVE"], default="SIMULATION", help="Gateway mode")
    parser.add_argument("--ws-port", type=int, default=8765, help="WebSocket port")
    parser.add_argument("--mqtt-port", type=int, default=1884, help="MQTT EMQX port")
    args = parser.parse_args()

    gateway = TwinGateway(mode=args.mode, ws_port=args.ws_port, mqtt_port=args.mqtt_port)
    await gateway.start()
    try:
        while True:
            await asyncio.sleep(3600)
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        await gateway.stop()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
