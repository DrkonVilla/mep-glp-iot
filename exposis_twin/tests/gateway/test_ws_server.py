"""Unit tests for Twin WebSocket Server and Gateway Composition (Task 4 / Gate G4)."""

import asyncio
import json
from unittest.mock import MagicMock
import pytest
import websockets

from exposis_twin.gateway.twin_state import TwinSnapshot
from exposis_twin.gateway.ws_server import TwinWebSocketServer
from exposis_twin.gateway.twin_gateway import TwinGateway


def create_dummy_snapshot(source="SIMULATION", device_id="demo-twin-01", risk="NORMAL"):
    return TwinSnapshot(
        source=source,
        deviceId=device_id,
        architecture="A2_EDGE",
        networkCondition="B1",
        brokerConnected=True,
        deviceOnline=True,
        telemetryFresh=True,
        risk=risk,
        sensors={
            "mq2": {"raw": 812, "baseline": 800.0, "delta": 12.0},
            "mq5": {"raw": 907, "baseline": 900.0, "delta": 7.0},
        },
        actuation={"logicalMitigation": False, "physicalMitigation": None},
        network={"latencyTargetMs": None, "jitterTargetMs": None, "lossTargetPct": None, "isDemonstrative": False, "label": None},
        observability={"lastTelemetryAgeMs": 0, "localStateObservable": True},
    )


def test_ws_server_broadcast_contract():
    async def _run():
        server = TwinWebSocketServer(host="127.0.0.1", port=8766)
        await server.start()
        try:
            uri = f"ws://127.0.0.1:{server.port}"
            async with websockets.connect(uri) as ws:
                dummy = create_dummy_snapshot()
                await server.broadcast(dummy)

                raw_msg = await asyncio.wait_for(ws.recv(), timeout=2.0)
                data = json.loads(raw_msg)

                # Validate WebSocket snapshot contract top-level keys
                assert data["type"] == "snapshot"
                assert data["source"] == "SIMULATION"
                assert data["deviceId"] == "demo-twin-01"
                assert data["risk"] == "NORMAL"
                assert data["riskLabel"] == "Umbrales provisionales pre-piloto"
                assert "sensors" in data
                assert "actuation" in data
                assert data["actuation"]["physicalMitigation"] is None
                assert "network" in data
                assert "observability" in data
        finally:
            await server.stop()

    asyncio.run(_run())


def test_ws_server_handles_multiple_clients_and_disconnect():
    async def _run():
        server = TwinWebSocketServer(host="127.0.0.1", port=8767)
        await server.start()
        try:
            uri = f"ws://127.0.0.1:{server.port}"
            ws1 = await websockets.connect(uri)
            ws2 = await websockets.connect(uri)

            assert len(server.connected_clients) == 2

            # Disconnect ws1
            await ws1.close()
            await asyncio.sleep(0.05)

            # Broadcast should reach remaining client without error
            dummy = create_dummy_snapshot()
            await server.broadcast(dummy)

            msg2 = await asyncio.wait_for(ws2.recv(), timeout=2.0)
            data2 = json.loads(msg2)
            assert data2["type"] == "snapshot"

            await ws2.close()
        finally:
            await server.stop()

    asyncio.run(_run())


def test_live_mode_rejects_synthetic_control():
    async def _run():
        gateway = TwinGateway(mode="LIVE", host="127.0.0.1", ws_port=8768)
        # Mock MQTT adapter to ensure no publish is called
        gateway.mqtt_adapter = MagicMock()

        await gateway.ws_server.start()
        try:
            uri = f"ws://127.0.0.1:{gateway.ws_server.port}"
            async with websockets.connect(uri) as ws:
                # Send control request that attempts to alter scenario in LIVE mode
                cmd = {"type": "control", "action": "setScenario", "value": "ALERT"}
                await ws.send(json.dumps(cmd))

                resp_raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                resp = json.loads(resp_raw)

                assert resp["type"] == "error"
                assert "prohibited" in resp["message"].lower() or "rejected" in resp["message"].lower()

                # Ensure MQTT publish was NEVER called
                assert not hasattr(gateway.mqtt_adapter, "publish") or not gateway.mqtt_adapter.publish.called
        finally:
            await gateway.ws_server.stop()

    asyncio.run(_run())


def test_simulation_mode_accepts_control_and_updates_state():
    async def _run():
        gateway = TwinGateway(mode="SIMULATION", host="127.0.0.1", ws_port=8769)
        await gateway.ws_server.start()
        try:
            uri = f"ws://127.0.0.1:{gateway.ws_server.port}"
            async with websockets.connect(uri) as ws:
                cmd = {"type": "control", "action": "setScenario", "value": "ALERT"}
                await ws.send(json.dumps(cmd))

                # Server should broadcast updated snapshot reflecting ALERT
                snap_raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                snap = json.loads(snap_raw)

                assert snap["type"] == "snapshot"
                assert snap["source"] == "SIMULATION"
                assert snap["risk"] == "ALERT"
                assert snap["deviceId"] == "demo-twin-01"
        finally:
            await gateway.ws_server.stop()

    asyncio.run(_run())


def test_gateway_freshness_ticker_evaluates_stale_telemetry_in_live_mode():
    async def _run():
        gateway = TwinGateway(mode="LIVE", host="127.0.0.1", ws_port=8770)
        # Inject an initial snapshot with timestamp in past
        initial_snap = create_dummy_snapshot(source="LIVE", device_id="esp32-01")
        gateway.latest_snapshot = initial_snap

        # Simulate 10 seconds passing without new telemetry (stale threshold = 5s)
        stale_snap = gateway.check_and_update_freshness(now_monotonic=initial_snap.received_monotonic + 10.0, stale_after_s=5.0)

        assert stale_snap is not None
        assert stale_snap.telemetryFresh is False
        assert stale_snap.observability["localStateObservable"] is False
        assert stale_snap.sensors["mq2"]["raw"] == 812
    asyncio.run(_run())
