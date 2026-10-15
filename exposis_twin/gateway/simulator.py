"""Deterministic Twin Simulator for EXPOSIS 2026.

Strict Invariants:
- Fixed device identity: demo-twin-01. Never esp32-01.
- source is strictly SIMULATION.
- physicalMitigation is strictly None (UI renders CONFIRMACIÓN FÍSICA N/D).
- B2 network carries PARÁMETROS DEMOSTRATIVOS label and targets (200ms / 50ms / 10%).
- A2 + B3 + ALERT demonstrates Edge continuity: local logical mitigation continues.
- A1 + B3 + ALERT demonstrates centralized failure: remote decision path broken.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import time
from typing import Any, AsyncIterator, Dict, Optional

from exposis_twin.gateway.twin_state import (
    DomainValidationError,
    TwinSnapshot,
    classify_risk,
)

SIMULATED_DEVICE_ID = "demo-twin-01"

SCENARIO_DELTAS = {
    "NORMAL": {"delta_mq2": 12.0, "delta_mq5": 7.0, "raw_mq2": 812, "raw_mq5": 907},
    "WARNING": {"delta_mq2": 220.0, "delta_mq5": 180.0, "raw_mq2": 1020, "raw_mq5": 1080},
    "ALERT": {"delta_mq2": 480.0, "delta_mq5": 420.0, "raw_mq2": 1280, "raw_mq5": 1320},
}


class TwinSimulator:
    """Deterministic state simulator for academic fair demonstration."""

    def __init__(
        self,
        architecture: str = "A2_EDGE",
        network: str = "B1",
        scenario: str = "NORMAL",
        event_source: str = "kitchen_2",
    ) -> None:
        self.architecture = architecture
        self.network_condition = network
        self.scenario = scenario
        self.event_source = event_source

    def set_architecture(self, value: str) -> None:
        if value not in {"A1_CENTRALIZED", "A1_HYBRID", "A2_EDGE"}:
            raise DomainValidationError(f"Invalid architecture: {value}")
        self.architecture = value

    def set_network(self, value: str) -> None:
        if value not in {"B1", "B2", "B3"}:
            raise DomainValidationError(f"Invalid network condition: {value}")
        self.network_condition = value

    def set_scenario(self, value: str) -> None:
        if value not in SCENARIO_DELTAS:
            raise DomainValidationError(f"Invalid scenario: {value}")
        self.scenario = value

    def snapshot(self) -> TwinSnapshot:
        """Generate current deterministic TwinSnapshot for demo-twin-01."""
        deltas = SCENARIO_DELTAS[self.scenario]
        risk = classify_risk(deltas["delta_mq2"], deltas["delta_mq5"])

        # Determine logical mitigation
        if risk == "ALERT":
            if self.architecture == "A2_EDGE":
                # Edge node acts autonomously regardless of B3 outage
                logical_mitigation = True
            else:
                # Centralized A1 path fails if network is B3 (outage)
                logical_mitigation = (self.network_condition != "B3")
        else:
            logical_mitigation = False

        # Invariant: physicalMitigation is ALWAYS None
        actuation = {
            "logicalMitigation": logical_mitigation,
            "physicalMitigation": None,
        }

        # Network parameters
        if self.network_condition == "B1":
            network_meta = {
                "latencyTargetMs": None,
                "jitterTargetMs": None,
                "lossTargetPct": None,
                "isDemonstrative": False,
                "label": "Red Ideal (B1)",
            }
        elif self.network_condition == "B2":
            network_meta = {
                "latencyTargetMs": 200,
                "jitterTargetMs": 50,
                "lossTargetPct": 10,
                "isDemonstrative": True,
                "label": "PARÁMETROS DEMOSTRATIVOS: Delay 200ms, Jitter 50ms, Loss 10%",
            }
        else:  # B3
            network_meta = {
                "latencyTargetMs": None,
                "jitterTargetMs": None,
                "lossTargetPct": 100,
                "isDemonstrative": True,
                "label": "INTERRUPCIÓN DE RED (B3)",
            }

        sensors = {
            "mq2": {
                "raw": deltas["raw_mq2"],
                "baseline": 800.0,
                "delta": deltas["delta_mq2"],
            },
            "mq5": {
                "raw": deltas["raw_mq5"],
                "baseline": 900.0,
                "delta": deltas["delta_mq5"],
            },
        }

        observability = {
            "lastTelemetryAgeMs": 0,
            "localStateObservable": True,
            "eventSource": self.event_source,
        }

        return TwinSnapshot(
            source="SIMULATION",
            deviceId=SIMULATED_DEVICE_ID,
            architecture=self.architecture,
            networkCondition=self.network_condition,
            brokerConnected=True,
            deviceOnline=True,
            telemetryFresh=True,
            risk=risk,
            sensors=sensors,
            actuation=actuation,
            network=network_meta,
            observability=observability,
            received_monotonic=time.monotonic(),
        )

    async def run_auto_demo(self, step_delay_s: float = 5.0) -> AsyncIterator[TwinSnapshot]:
        """Execute automated fair demo choreography (~32s total with standard step delays)."""
        phases = [
            # Phase 1: Baseline Normal
            ("A2_EDGE", "B1", "NORMAL", "kitchen_2"),
            # Phase 2: Warning - Gas accumulation detected at cooking station 2
            ("A2_EDGE", "B1", "WARNING", "kitchen_2"),
            # Phase 3: Alert - Threshold exceeded, Edge autonomous mitigation triggered
            ("A2_EDGE", "B1", "ALERT", "kitchen_2"),
            # Phase 4: Network impairment B2 (demonstrative parameters)
            ("A2_EDGE", "B2", "ALERT", "kitchen_2"),
            # Phase 5: Severe network outage B3 - Autonomous Edge resilience demonstrated
            ("A2_EDGE", "B3", "ALERT", "kitchen_2"),
            # Phase 6: Network restored B1, gas purged, return to NORMAL
            ("A2_EDGE", "B1", "NORMAL", "kitchen_2"),
        ]

        for arch, net, scen, src in phases:
            self.architecture = arch
            self.network_condition = net
            self.scenario = scen
            self.event_source = src

            yield self.snapshot()

            if step_delay_s > 0:
                await asyncio.sleep(step_delay_s)
