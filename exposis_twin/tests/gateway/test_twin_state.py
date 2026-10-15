import math
import pytest
from exposis_twin.gateway.twin_state import (
    classify_risk,
    normalize_telemetry,
    TwinSnapshot,
    DomainValidationError,
)


def test_classify_risk_exact_boundary_vectors():
    # delta < 150 -> NORMAL
    assert classify_risk(0.0, 0.0) == "NORMAL"
    assert classify_risk(149.999, 0.0) == "NORMAL"
    assert classify_risk(0.0, 149.999) == "NORMAL"

    # 150 <= delta < 400 -> WARNING
    assert classify_risk(150.0, 0.0) == "WARNING"
    assert classify_risk(0.0, 150.0) == "WARNING"
    assert classify_risk(399.999, 100.0) == "WARNING"
    assert classify_risk(100.0, 399.999) == "WARNING"

    # delta >= 400 -> ALERT
    assert classify_risk(400.0, 0.0) == "ALERT"
    assert classify_risk(0.0, 400.0) == "ALERT"
    assert classify_risk(400.001, 500.0) == "ALERT"


def test_classify_risk_always_uses_max_delta():
    assert classify_risk(10.0, 450.0) == "ALERT"
    assert classify_risk(250.0, 50.0) == "WARNING"
    assert classify_risk(140.0, 149.0) == "NORMAL"


def test_normalize_valid_telemetry_payload():
    payload = {
        "seq": 152,
        "device_id": "esp32-01",
        "trial_id": "T001",
        "arch_mode": "A2_EDGE",
        "raw_mq2": 812,
        "raw_mq5": 907,
        "baseline_mq2": 800.0,
        "baseline_mq5": 900.0,
        "delta_mq2": 12.0,
        "delta_mq5": 7.0,
    }
    snapshot = normalize_telemetry(payload, source="LIVE")
    assert snapshot.source == "LIVE"
    assert snapshot.deviceId == "esp32-01"
    assert snapshot.architecture == "A2_EDGE"
    assert snapshot.risk == "NORMAL"
    assert snapshot.sensors["mq2"] == {"raw": 812, "baseline": 800.0, "delta": 12.0}
    assert snapshot.sensors["mq5"] == {"raw": 907, "baseline": 900.0, "delta": 7.0}
    assert snapshot.actuation["logicalMitigation"] is False
    assert snapshot.actuation["physicalMitigation"] is None
    assert snapshot.observability["localStateObservable"] is True
    assert snapshot.telemetryFresh is True

    as_dict = snapshot.to_dict()
    assert as_dict["type"] == "snapshot"
    assert as_dict["deviceId"] == "esp32-01"
    assert as_dict["actuation"]["physicalMitigation"] is None


def test_normalize_alert_sets_logical_mitigation_and_preserves_physical_none():
    payload = {
        "seq": 153,
        "device_id": "esp32-01",
        "arch_mode": "A2_EDGE",
        "raw_mq2": 1250,
        "raw_mq5": 900,
        "baseline_mq2": 800.0,
        "baseline_mq5": 900.0,
        "delta_mq2": 450.0,
        "delta_mq5": 0.0,
    }
    snapshot = normalize_telemetry(payload, source="LIVE")
    assert snapshot.risk == "ALERT"
    assert snapshot.actuation["logicalMitigation"] is True
    assert snapshot.actuation["physicalMitigation"] is None


@pytest.mark.parametrize(
    "missing_field",
    [
        "raw_mq2",
        "raw_mq5",
        "baseline_mq2",
        "baseline_mq5",
        "delta_mq2",
        "delta_mq5",
        "device_id",
        "arch_mode",
    ],
)
def test_missing_required_fields_raises_domain_error(missing_field):
    base = {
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
    del base[missing_field]
    with pytest.raises(DomainValidationError):
        normalize_telemetry(base, source="LIVE")


@pytest.mark.parametrize("bad_val", [float("nan"), float("inf"), float("-inf"), "corrupt", None])
def test_non_finite_and_non_numeric_deltas_are_rejected(bad_val):
    payload = {
        "device_id": "esp32-01",
        "arch_mode": "A2_EDGE",
        "raw_mq2": 800,
        "raw_mq5": 900,
        "baseline_mq2": 800.0,
        "baseline_mq5": 900.0,
        "delta_mq2": bad_val,
        "delta_mq5": 0.0,
    }
    with pytest.raises(DomainValidationError):
        normalize_telemetry(payload, source="LIVE")


def test_unsupported_architecture_is_rejected():
    payload = {
        "device_id": "esp32-01",
        "arch_mode": "UNSUPPORTED_ARCH",
        "raw_mq2": 800,
        "raw_mq5": 900,
        "baseline_mq2": 800.0,
        "baseline_mq5": 900.0,
        "delta_mq2": 10.0,
        "delta_mq5": 10.0,
    }
    with pytest.raises(DomainValidationError):
        normalize_telemetry(payload, source="LIVE")


def test_freshness_updates_observation_without_mutating_sensors():
    payload = {
        "device_id": "esp32-01",
        "arch_mode": "A2_EDGE",
        "raw_mq2": 810,
        "raw_mq5": 910,
        "baseline_mq2": 800.0,
        "baseline_mq5": 900.0,
        "delta_mq2": 10.0,
        "delta_mq5": 10.0,
    }
    snapshot = normalize_telemetry(payload, source="LIVE", received_monotonic=100.0)
    assert snapshot.telemetryFresh is True
    assert snapshot.observability["lastTelemetryAgeMs"] == 0

    # Simulate 2 seconds later with 5-second freshness threshold -> still fresh
    updated_fresh = snapshot.with_freshness(now_monotonic=102.0, stale_after_s=5.0)
    assert updated_fresh.telemetryFresh is True
    assert updated_fresh.observability["lastTelemetryAgeMs"] == 2000
    assert updated_fresh.sensors["mq2"]["raw"] == 810

    # Simulate 6 seconds later with 5-second freshness threshold -> stale
    updated_stale = snapshot.with_freshness(now_monotonic=106.0, stale_after_s=5.0)
    assert updated_stale.telemetryFresh is False
    assert updated_stale.observability["lastTelemetryAgeMs"] == 6000
    # Sensor values must not be zeroed or mutated
    assert updated_stale.sensors["mq2"] == {"raw": 810, "baseline": 800.0, "delta": 10.0}
    assert updated_stale.sensors["mq5"] == {"raw": 910, "baseline": 900.0, "delta": 10.0}
    # In LIVE, if stale, local state is no longer observable
    assert updated_stale.observability["localStateObservable"] is False
