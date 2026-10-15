import json

from integration.scenarios import (
    dry_run_b1_parity,
    dry_run_b3_outage,
    dry_run_s5_recovery,
    dry_run_s6_payload,
    detect_sensor_fault,
    dry_run_s7_unsafe_off,
)


def test_b1_a1_a2_rule_parity_for_identical_vector():
    result = dry_run_b1_parity(delta_mq2=410.0, delta_mq5=100.0)
    assert result.a1_state == "ALERT"
    assert result.a2_state == "ALERT"
    assert result.same_prediction is True
    assert result.a1_path == "MQTT_CENTRAL"
    assert result.a2_path == "LOCAL_EDGE"


def test_b3_outage_keeps_a2_local_action_but_a1_has_no_central_command():
    result = dry_run_b3_outage(delta_mq2=450.0, delta_mq5=0.0)
    assert result.a2_state == "ALERT"
    assert result.a2_logical_mitigation == 1
    assert result.a1_command_received == 0
    assert result.firmware_responsive == 1


def test_s5_recovery_uses_host_monotonic_only_and_does_not_change_edge_state():
    result = dry_run_s5_recovery(t0_ns=1_000_000_000, t1_ns=1_250_000_000, edge_state="ALERT")
    assert result.i8_ms == 250.0
    assert result.edge_state_before == "ALERT"
    assert result.edge_state_after == "ALERT"


def test_s6a_malformed_payload_is_isolated():
    result = dry_run_s6_payload(b"{bad-json")
    assert result.rejected == 1
    assert result.fault_class == "SW_PAYLOAD"


def test_s6b_detects_zero_saturation_and_stuck_but_not_normal_variation():
    assert detect_sensor_fault([0, 0, 0]) == "SENSOR_ZERO"
    assert detect_sensor_fault([4095, 4095, 4095]) == "SENSOR_SATURATION"
    assert detect_sensor_fault([1234] * 8) == "SENSOR_STUCK"
    assert detect_sensor_fault([1200, 1202, 1199, 1205, 1201, 1206, 1198, 1203]) is None


def test_s7_rejects_remote_off_during_alert_symmetrically():
    a1 = dry_run_s7_unsafe_off("A1_CENTRALIZED", "ALERT")
    a2 = dry_run_s7_unsafe_off("A2_EDGE", "ALERT")
    assert a1.status == "REJECTED" and a1.reason == "ACTIVE_ALERT"
    assert a2.status == "REJECTED" and a2.reason == "ACTIVE_ALERT"
