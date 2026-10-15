from __future__ import annotations

from dataclasses import dataclass

from host.decision_service import DecisionEngine, parse_telemetry
from host.mep_protocol import ArchitectureMode, RiskLevel, evaluate_risk
from host.metrics import compute_i8


@dataclass(frozen=True)
class ParityResult:
    a1_state: str
    a2_state: str
    same_prediction: bool
    a1_path: str = "MQTT_CENTRAL"
    a2_path: str = "LOCAL_EDGE"


@dataclass(frozen=True)
class OutageResult:
    a2_state: str
    a2_logical_mitigation: int
    a1_command_received: int
    firmware_responsive: int


@dataclass(frozen=True)
class RecoveryResult:
    i8_ms: float | None
    edge_state_before: str
    edge_state_after: str


@dataclass(frozen=True)
class RejectionResult:
    rejected: int
    fault_class: str


@dataclass(frozen=True)
class CommandSafetyResult:
    status: str
    reason: str


def dry_run_b1_parity(delta_mq2: float, delta_mq5: float) -> ParityResult:
    """Evaluate one identical input vector through the A1 and A2 decision paths."""
    a2_state = evaluate_risk(delta_mq2, delta_mq5)

    payload = (
        '{"arch_mode":"A1_CENTRALIZED","seq":1,'
        f'"delta_mq2":{float(delta_mq2)},"delta_mq5":{float(delta_mq5)},'
        '"trial_id":"DRY-B1"}'
    ).encode("utf-8")
    telemetry = parse_telemetry(payload)
    engine = DecisionEngine()
    command = engine.handle("esp32-01", telemetry)

    # DecisionEngine suppresses an initial NORMAL command because NORMAL is its
    # default state. The A1 predicted state still comes from the same shared rule.
    a1_state = command.target_state if command is not None else evaluate_risk(delta_mq2, delta_mq5)
    return ParityResult(
        a1_state=a1_state.value,
        a2_state=a2_state.value,
        same_prediction=a1_state is a2_state,
    )


def dry_run_b3_outage(delta_mq2: float, delta_mq5: float) -> OutageResult:
    """Model the architectural expectation when the broker path is unavailable."""
    edge_state = evaluate_risk(delta_mq2, delta_mq5)
    return OutageResult(
        a2_state=edge_state.value,
        a2_logical_mitigation=int(edge_state is RiskLevel.ALERT),
        a1_command_received=0,
        firmware_responsive=1,
    )


def dry_run_s5_recovery(t0_ns: int, t1_ns: int, edge_state: str) -> RecoveryResult:
    """Calculate communication recovery without changing the local edge state."""
    state = RiskLevel(edge_state).value
    return RecoveryResult(compute_i8(t0_ns, t1_ns), state, state)


def dry_run_s6_payload(payload: bytes) -> RejectionResult:
    telemetry = parse_telemetry(payload)
    return RejectionResult(
        rejected=int(telemetry is None),
        fault_class="SW_PAYLOAD" if telemetry is None else "NONE",
    )


def detect_sensor_fault(samples: list[int] | tuple[int, ...]) -> str | None:
    """Classify deterministic S6b injections; do not infer faults from ordinary noise."""
    if not samples:
        return None
    if all(value == 0 for value in samples):
        return "SENSOR_ZERO"
    if all(value == 4095 for value in samples):
        return "SENSOR_SATURATION"
    if len(samples) >= 8 and len(set(samples)) == 1:
        return "SENSOR_STUCK"
    return None


def dry_run_s7_unsafe_off(architecture_mode: str, risk_state: str) -> CommandSafetyResult:
    # Validate named modes instead of silently accepting an invented architecture.
    ArchitectureMode(architecture_mode)
    risk = RiskLevel(risk_state)
    if risk is RiskLevel.ALERT:
        return CommandSafetyResult("REJECTED", "ACTIVE_ALERT")
    return CommandSafetyResult("ACCEPTED", "NONE")
