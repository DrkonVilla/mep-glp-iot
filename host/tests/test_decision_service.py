import json
import pytest

from host.decision_service import DecisionEngine, parse_telemetry
from host.mep_protocol import RiskLevel


def payload(**overrides):
    base = {
        "arch_mode": "A1_CENTRALIZED",
        "seq": 1,
        "delta_mq2": 10.0,
        "delta_mq5": 20.0,
    }
    base.update(overrides)
    return json.dumps(base).encode()


def test_valid_a1_transition_returns_command():
    engine = DecisionEngine()
    telemetry = parse_telemetry(payload(delta_mq2=400.0))
    cmd = engine.handle("esp32-01", telemetry)
    assert cmd is not None
    assert cmd.target_state is RiskLevel.ALERT
    assert cmd.seq == 1


def test_valid_a2_telemetry_never_causes_a1_command():
    engine = DecisionEngine()
    telemetry = parse_telemetry(payload(arch_mode="A2_EDGE", delta_mq2=400.0))
    assert engine.handle("esp32-01", telemetry) is None


@pytest.mark.parametrize(
    "bad",
    [
        b"not-json",
        json.dumps({"arch_mode": "A1_CENTRALIZED", "seq": 1, "delta_mq2": 10}).encode(),
        json.dumps({"arch_mode": "A1_CENTRALIZED", "seq": "x", "delta_mq2": 10, "delta_mq5": 20}).encode(),
        json.dumps({"arch_mode": "A1_CENTRALIZED", "seq": 1, "delta_mq2": None, "delta_mq5": 20}).encode(),
    ],
)
def test_malformed_telemetry_is_rejected(bad):
    assert parse_telemetry(bad) is None


def test_duplicate_and_out_of_order_sequence_are_ignored():
    engine = DecisionEngine()
    assert engine.handle("esp32-01", parse_telemetry(payload(seq=5, delta_mq2=400))) is not None
    assert engine.handle("esp32-01", parse_telemetry(payload(seq=5, delta_mq2=10))) is None
    assert engine.handle("esp32-01", parse_telemetry(payload(seq=4, delta_mq2=10))) is None


def test_same_state_does_not_publish_duplicate_command():
    engine = DecisionEngine()
    assert engine.handle("esp32-01", parse_telemetry(payload(seq=1, delta_mq2=400))) is not None
    assert engine.handle("esp32-01", parse_telemetry(payload(seq=2, delta_mq2=450))) is None


@pytest.mark.parametrize(
    "delta,expected",
    [(149.999, RiskLevel.NORMAL), (150, RiskLevel.WARNING), (399.999, RiskLevel.WARNING), (400, RiskLevel.ALERT)],
)
def test_decision_engine_matches_frozen_boundary_vectors(delta, expected):
    engine = DecisionEngine()
    cmd = engine.handle("esp32-01", parse_telemetry(payload(seq=1, delta_mq2=delta)))
    if expected is RiskLevel.NORMAL:
        assert cmd is None
    else:
        assert cmd.target_state is expected

def test_command_preserves_device_and_trial_identity():
    engine = DecisionEngine()
    telemetry = parse_telemetry(payload(seq=10, delta_mq2=400, trial_id="T010"))
    cmd = engine.handle("esp32-01", telemetry)
    assert cmd.device_id == "esp32-01"
    assert cmd.trial_id == "T010"
    assert cmd.as_payload()["device_id"] == "esp32-01"
    assert cmd.as_payload()["trial_id"] == "T010"

import pytest


@pytest.mark.parametrize("bad_value", [float("inf"), float("-inf"), float("nan")])
def test_non_finite_sensor_deltas_are_rejected(bad_value):
    payload = json.dumps({
        "arch_mode": "A1_CENTRALIZED",
        "seq": 77,
        "delta_mq2": bad_value,
        "delta_mq5": 10.0,
    }).encode()
    assert parse_telemetry(payload) is None
