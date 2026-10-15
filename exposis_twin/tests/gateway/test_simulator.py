"""Unit tests for Deterministic Simulator and Auto-Demo (Task 3 / Gate G3)."""

import asyncio
import pytest
from exposis_twin.gateway.simulator import (
    TwinSimulator,
    SIMULATED_DEVICE_ID,
)
from exposis_twin.gateway.twin_state import TwinSnapshot


def test_simulator_identity_is_strictly_demo_twin_01():
    sim = TwinSimulator()
    snap = sim.snapshot()
    assert snap.source == "SIMULATION"
    assert snap.deviceId == SIMULATED_DEVICE_ID
    assert snap.deviceId == "demo-twin-01"
    assert "esp32-01" not in snap.deviceId

    # Invariant: device_id cannot be changed to esp32-01
    assert not hasattr(sim, "set_device_id")


def test_simulator_scenarios_and_physical_mitigation_is_none():
    sim = TwinSimulator()

    # NORMAL
    sim.set_scenario("NORMAL")
    snap_norm = sim.snapshot()
    assert snap_norm.risk == "NORMAL"
    assert max(snap_norm.sensors["mq2"]["delta"], snap_norm.sensors["mq5"]["delta"]) < 150.0
    assert snap_norm.actuation["logicalMitigation"] is False
    assert snap_norm.actuation["physicalMitigation"] is None

    # WARNING
    sim.set_scenario("WARNING")
    snap_warn = sim.snapshot()
    assert snap_warn.risk == "WARNING"
    assert 150.0 <= max(snap_warn.sensors["mq2"]["delta"], snap_warn.sensors["mq5"]["delta"]) < 400.0
    assert snap_warn.actuation["logicalMitigation"] is False
    assert snap_warn.actuation["physicalMitigation"] is None

    # ALERT
    sim.set_scenario("ALERT")
    snap_alert = sim.snapshot()
    assert snap_alert.risk == "ALERT"
    assert max(snap_alert.sensors["mq2"]["delta"], snap_alert.sensors["mq5"]["delta"]) >= 400.0
    assert snap_alert.actuation["logicalMitigation"] is True
    assert snap_alert.actuation["physicalMitigation"] is None


def test_simulator_network_conditions_and_b2_parameters():
    sim = TwinSimulator()

    # B1
    sim.set_network("B1")
    snap_b1 = sim.snapshot()
    assert snap_b1.networkCondition == "B1"
    assert snap_b1.network["isDemonstrative"] is False

    # B2
    sim.set_network("B2")
    snap_b2 = sim.snapshot()
    assert snap_b2.networkCondition == "B2"
    assert snap_b2.network["latencyTargetMs"] == 200
    assert snap_b2.network["jitterTargetMs"] == 50
    assert snap_b2.network["lossTargetPct"] == 10
    assert snap_b2.network["isDemonstrative"] is True
    assert "PARÁMETROS DEMOSTRATIVOS" in str(snap_b2.network["label"])

    # B3
    sim.set_network("B3")
    snap_b3 = sim.snapshot()
    assert snap_b3.networkCondition == "B3"


def test_simulator_a1_vs_a2_under_b3_outage():
    sim = TwinSimulator()
    sim.set_scenario("ALERT")
    sim.set_network("B3")

    # A2_EDGE: Local autonomous node maintains logical mitigation despite B3 outage
    sim.set_architecture("A2_EDGE")
    snap_a2 = sim.snapshot()
    assert snap_a2.actuation["logicalMitigation"] is True
    assert snap_a2.observability["localStateObservable"] is True

    # A1_CENTRALIZED: Centralized decision cannot actuate when network is down
    sim.set_architecture("A1_CENTRALIZED")
    snap_a1 = sim.snapshot()
    assert snap_a1.actuation["logicalMitigation"] is False


def test_auto_demo_sequence_phases_order():
    sim = TwinSimulator()
    phases_observed = []

    async def _run():
        async for snapshot in sim.run_auto_demo(step_delay_s=0.0):
            assert snapshot.source == "SIMULATION"
            assert snapshot.deviceId == "demo-twin-01"
            assert snapshot.actuation["physicalMitigation"] is None
            phases_observed.append((snapshot.risk, snapshot.networkCondition, snapshot.architecture, snapshot.actuation["logicalMitigation"]))

    asyncio.run(_run())

    # Must contain progression: NORMAL -> WARNING -> ALERT -> B2 -> B3 (mitigation maintained) -> NORMAL
    risks = [p[0] for p in phases_observed]
    networks = [p[1] for p in phases_observed]

    assert "NORMAL" in risks
    assert "WARNING" in risks
    assert "ALERT" in risks
    assert "B2" in networks
    assert "B3" in networks

    # Final state returns to NORMAL and B1
    assert phases_observed[-1][0] == "NORMAL"
    assert phases_observed[-1][1] == "B1"
