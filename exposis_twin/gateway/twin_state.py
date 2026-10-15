"""Twin State Domain Model and Safe Normalization for EXPOSIS 2026.

Ensures strict invariant adherence:
- Provisional pre-pilot thresholds: < 150 -> NORMAL, 150 <= delta < 400 -> WARNING, >= 400 -> ALERT.
- Risk classification always takes max(delta_mq2, delta_mq5).
- physicalMitigation is ALWAYS None / null until verified independent physical feedback exists.
- Observability and freshness tracking without corrupting sensor data.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import datetime, timezone
import math
import time
from typing import Any, Dict, Optional


SUPPORTED_ARCHITECTURES = {"A1_CENTRALIZED", "A1_HYBRID", "A2_EDGE"}
SUPPORTED_SOURCES = {"LIVE", "SIMULATION"}
SUPPORTED_NETWORKS = {"B1", "B2", "B3"}


class DomainValidationError(ValueError):
    """Raised when a telemetry or twin state payload violates domain invariants."""
    pass


def classify_risk(delta_mq2: float, delta_mq5: float) -> str:
    """Classify risk level from gas sensor deltas according to pre-pilot thresholds.

    - max(delta_mq2, delta_mq5) < 150 -> NORMAL
    - 150 <= max(delta_mq2, delta_mq5) < 400 -> WARNING
    - max(delta_mq2, delta_mq5) >= 400 -> ALERT
    """
    for val, name in [(delta_mq2, "delta_mq2"), (delta_mq5, "delta_mq5")]:
        if val is None or not isinstance(val, (int, float)) or isinstance(val, bool) or not math.isfinite(val):
            raise DomainValidationError(f"Invalid non-finite or non-numeric value for {name}: {val!r}")

    max_delta = max(float(delta_mq2), float(delta_mq5))
    if max_delta < 150.0:
        return "NORMAL"
    elif max_delta < 400.0:
        return "WARNING"
    else:
        return "ALERT"


@dataclass
class TwinSnapshot:
    source: str
    deviceId: str
    architecture: str
    risk: str
    sensors: Dict[str, Dict[str, Any]]
    actuation: Dict[str, Any]
    observability: Dict[str, Any]
    telemetryFresh: bool
    networkCondition: str = "B1"
    brokerConnected: bool = True
    deviceOnline: bool = True
    network: Dict[str, Any] = field(
        default_factory=lambda: {
            "latencyTargetMs": None,
            "jitterTargetMs": None,
            "lossTargetPct": None,
            "isDemonstrative": False,
            "label": None,
        }
    )
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    received_monotonic: float = field(default_factory=time.monotonic)
    riskLabel: str = "Umbrales provisionales pre-piloto"

    def __post_init__(self) -> None:
        if self.source not in SUPPORTED_SOURCES:
            raise DomainValidationError(f"Invalid twin source: {self.source}")
        if self.architecture not in SUPPORTED_ARCHITECTURES:
            raise DomainValidationError(f"Unsupported architecture: {self.architecture}")
        if self.networkCondition not in SUPPORTED_NETWORKS:
            raise DomainValidationError(f"Unsupported network condition: {self.networkCondition}")
        # Invariant: physicalMitigation MUST be None
        if self.actuation.get("physicalMitigation") is not None:
            raise DomainValidationError("physicalMitigation must remain None until independent physical feedback exists")

    def with_freshness(self, now_monotonic: float, stale_after_s: float = 5.0) -> TwinSnapshot:
        """Return a copy of the snapshot with updated freshness and age without mutating sensor values."""
        age_s = max(0.0, now_monotonic - self.received_monotonic)
        age_ms = int(age_s * 1000)
        is_fresh = age_s <= stale_after_s

        new_obs = copy.deepcopy(self.observability)
        new_obs["lastTelemetryAgeMs"] = age_ms
        if not is_fresh and self.source == "LIVE":
            new_obs["localStateObservable"] = False

        return TwinSnapshot(
            source=self.source,
            deviceId=self.deviceId,
            architecture=self.architecture,
            risk=self.risk,
            sensors=copy.deepcopy(self.sensors),
            actuation=copy.deepcopy(self.actuation),
            observability=new_obs,
            telemetryFresh=is_fresh,
            networkCondition=self.networkCondition,
            brokerConnected=self.brokerConnected,
            deviceOnline=self.deviceOnline,
            network=copy.deepcopy(self.network),
            timestamp=self.timestamp,
            received_monotonic=self.received_monotonic,
            riskLabel=self.riskLabel,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize snapshot to dictionary matching the WebSocket contract."""
        return {
            "type": "snapshot",
            "timestamp": self.timestamp,
            "source": self.source,
            "deviceId": self.deviceId,
            "architecture": self.architecture,
            "networkCondition": self.networkCondition,
            "brokerConnected": self.brokerConnected,
            "deviceOnline": self.deviceOnline,
            "telemetryFresh": self.telemetryFresh,
            "risk": self.risk,
            "riskLabel": self.riskLabel,
            "sensors": self.sensors,
            "actuation": self.actuation,
            "network": self.network,
            "observability": self.observability,
        }


def normalize_telemetry(
    payload: Dict[str, Any],
    source: str = "LIVE",
    received_monotonic: Optional[float] = None,
) -> TwinSnapshot:
    """Validate, classify, and normalize a raw telemetry payload into a TwinSnapshot."""
    if not isinstance(payload, dict):
        raise DomainValidationError("Telemetry payload must be a dictionary")

    required_fields = [
        "device_id",
        "arch_mode",
        "raw_mq2",
        "raw_mq5",
        "baseline_mq2",
        "baseline_mq5",
        "delta_mq2",
        "delta_mq5",
    ]
    for rf in required_fields:
        if rf not in payload:
            raise DomainValidationError(f"Missing required telemetry field: {rf}")

    device_id = str(payload["device_id"])
    arch_mode = str(payload["arch_mode"])
    if arch_mode not in SUPPORTED_ARCHITECTURES:
        raise DomainValidationError(f"Unsupported architecture: {arch_mode}")

    # Validate numbers
    numeric_fields = ["raw_mq2", "raw_mq5", "baseline_mq2", "baseline_mq5", "delta_mq2", "delta_mq5"]
    parsed_nums: Dict[str, float] = {}
    for nf in numeric_fields:
        val = payload[nf]
        if val is None or not isinstance(val, (int, float)) or isinstance(val, bool) or not math.isfinite(val):
            raise DomainValidationError(f"Non-numeric or non-finite value for {nf}: {val!r}")
        parsed_nums[nf] = float(val)

    # Classify risk
    risk = classify_risk(parsed_nums["delta_mq2"], parsed_nums["delta_mq5"])
    logical_mitigation = (risk == "ALERT")

    sensors = {
        "mq2": {
            "raw": int(parsed_nums["raw_mq2"]) if parsed_nums["raw_mq2"].is_integer() else parsed_nums["raw_mq2"],
            "baseline": parsed_nums["baseline_mq2"],
            "delta": parsed_nums["delta_mq2"],
        },
        "mq5": {
            "raw": int(parsed_nums["raw_mq5"]) if parsed_nums["raw_mq5"].is_integer() else parsed_nums["raw_mq5"],
            "baseline": parsed_nums["baseline_mq5"],
            "delta": parsed_nums["delta_mq5"],
        },
    }

    actuation = {
        "logicalMitigation": logical_mitigation,
        "physicalMitigation": None,  # Invariant: always None
    }

    observability = {
        "localStateObservable": True,
        "lastTelemetryAgeMs": 0,
    }

    mono = time.monotonic() if received_monotonic is None else received_monotonic

    return TwinSnapshot(
        source=source,
        deviceId=device_id,
        architecture=arch_mode,
        risk=risk,
        sensors=sensors,
        actuation=actuation,
        observability=observability,
        telemetryFresh=True,
        received_monotonic=mono,
    )
