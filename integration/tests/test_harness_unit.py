import json

from integration.harness import TrialHarness


def base_harness():
    return TrialHarness(
        {
            "session_id": "S001",
            "experimental_date": "2026-10-15",
            "trial_id": "T001",
            "block_id": "BLK01",
            "pair_order": "A1_then_A2",
            "scenario_id": "S4",
            "architecture_mode": "A2_EDGE",
            "network_condition": "B2",
            "device_id": "esp32-01",
            "ground_truth_event": 1,
            "Tmax_ms": 1000.0,
        }
    )


def summary(**overrides):
    data = {
        "event": "TRIAL_SUMMARY",
        "device_id": "esp32-01",
        "trial_id": "T001",
        "arch_mode": "A2_EDGE",
        "mq2_baseline": 800.0,
        "mq5_baseline": 900.0,
        "baseline_sd_mq2": 5.0,
        "baseline_sd_mq5": 6.0,
        "mq2_peak_raw": 1300,
        "mq5_peak_raw": 1250,
        "mq2_max_delta": 500.0,
        "mq5_max_delta": 350.0,
        "t_stimulus_us": 1_000_000,
        "t_threshold_us": 1_200_000,
        "t_decision_us": 1_250_000,
        "t_actuation_gpio_us": 1_400_000,
        "t_actuator_feedback_us": 0,
        "I4_gpio_mitigation": 1,
        "I4_physical_mitigation": "NA",
    }
    data.update(overrides)
    return json.dumps(data)


def test_valid_summary_builds_trial_record_and_metrics():
    h = base_harness()
    assert h.ingest_serial_line(summary()) is True
    record = h.finalize().to_mapping()
    assert record["I1_T_decision_ms"] == 50.0
    assert record["I2_T_response_ms"] == 400.0
    assert record["I4_gpio_mitigation"] == 1
    assert record["I4_physical_mitigation"] == "NA"
    assert record["trial_valid"] == 1


def test_malformed_json_invalidates_as_logger_corruption_and_cannot_complete():
    h = base_harness()
    assert h.ingest_serial_line("{not-json") is False
    record = h.finalize().to_mapping()
    assert record["trial_valid"] == 0
    assert record["exclusion_reason"] == "ERR_04_LOGGER_CORRUPTION"


def test_duplicate_summary_is_ignored_not_double_completed():
    h = base_harness()
    line = summary()
    assert h.ingest_serial_line(line) is True
    assert h.ingest_serial_line(line) is False
    assert h.summary_count == 1
    assert h.finalize().to_mapping()["trial_id"] == "T001"


def test_missing_stimulus_keeps_i2_na_without_fabricating_latency():
    h = base_harness()
    h.ingest_serial_line(summary(t_stimulus_us=0))
    record = h.finalize().to_mapping()
    assert record["I2_T_response_ms"] is None
    assert record["trial_valid"] == 1


def test_unexpected_reset_fault_invalidates_trial():
    h = base_harness()
    h.ingest_serial_line(json.dumps({
        "event": "FAULT",
        "device_id": "esp32-01",
        "trial_id": "T001",
        "code": "ESP32_UNEXPECTED_RESET",
    }))
    record = h.finalize().to_mapping()
    assert record["trial_valid"] == 0
    assert record["exclusion_reason"] == "ERR_06_ESP32_UNEXPECTED_RESET"


def test_summary_for_wrong_trial_is_rejected_as_corrupt_input():
    h = base_harness()
    h.ingest_serial_line(summary(trial_id="T999"))
    record = h.finalize().to_mapping()
    assert record["trial_valid"] == 0
    assert record["exclusion_reason"] == "ERR_04_LOGGER_CORRUPTION"


def test_s0_alert_state_sets_trial_false_alarm_flag():
    h = TrialHarness(
        {
            "session_id": "S001", "experimental_date": "2026-10-15",
            "trial_id": "T001", "block_id": "BLK01", "pair_order": "A2_then_A1",
            "scenario_id": "S0", "architecture_mode": "A2_EDGE", "network_condition": "B1",
            "device_id": "esp32-01", "ground_truth_event": 0, "Tmax_ms": 1000.0,
        }
    )
    h.ingest_serial_line(json.dumps({
        "event": "TRIAL_STATE", "device_id": "esp32-01", "trial_id": "T001", "risk_level": "ALERT"
    }))
    h.ingest_serial_line(summary(t_stimulus_us=0, t_threshold_us=0, t_decision_us=0, t_actuation_gpio_us=0, I4_gpio_mitigation=0))
    assert h.finalize().to_mapping()["I5_trial_false_alarm"] == 1


def test_sensor_fault_event_sets_i6_and_fault_class_without_invalidating_trial():
    h = base_harness()
    h.ingest_serial_line(json.dumps({
        "event": "FAULT", "device_id": "esp32-01", "trial_id": "T001", "code": "SENSOR_STUCK"
    }))
    h.ingest_serial_line(summary())
    row = h.finalize().to_mapping()
    assert row["I6_invalid_rejected"] == 1
    assert row["fault_class"] == "SENSOR_STUCK"
    assert row["trial_valid"] == 1


def test_active_alert_rejection_ack_sets_i7_and_reason():
    h = base_harness()
    h.ingest_serial_line(json.dumps({
        "event": "ACK", "device_id": "esp32-01", "trial_id": "T001",
        "seq": 42, "status": "REJECTED", "reason": "ACTIVE_ALERT"
    }))
    h.ingest_serial_line(summary())
    row = h.finalize().to_mapping()
    assert row["I7_unsafe_cmd_rejected"] == 1
    assert row["cmd_reject_reason"] == "ACTIVE_ALERT"


def test_host_recovery_timestamps_populate_i8_from_one_clock_domain():
    h = base_harness()
    h.record_broker_recovery(1_000_000_000, 1_275_000_000)
    h.ingest_serial_line(summary())
    row = h.finalize().to_mapping()
    assert row["t0_broker_ready_ns"] == 1_000_000_000
    assert row["t1_first_valid_telemetry_ns"] == 1_275_000_000
    assert row["I8_T_recovery_ms"] == 275.0


def test_i4_is_zero_when_gpio_activates_after_tmax_even_if_firmware_reports_active():
    h = base_harness()
    h.ingest_serial_line(summary(t_actuation_gpio_us=2_500_000, I4_gpio_mitigation=1))
    row = h.finalize().to_mapping()
    assert row["I4_gpio_mitigation"] == 0
    assert row["I2_T_response_ms"] is None


def test_malformed_payload_rejection_ack_sets_i6_software_fault():
    h = TrialHarness({
        **base_harness().base,
        "scenario_id": "S6a",
    })
    h.ingest_serial_line(json.dumps({
        "event": "ACK", "device_id": "esp32-01", "trial_id": "T001",
        "seq": 0, "status": "REJECTED", "reason": "MALFORMED_JSON"
    }))
    h.ingest_serial_line(summary())
    row = h.finalize().to_mapping()
    assert row["I6_invalid_rejected"] == 1
    assert row["fault_class"] == "SW_PAYLOAD"
