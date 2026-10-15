import pytest

from host.trial_schema import TRIAL_COLUMNS, TrialRecord

EXPECTED = [
    "session_id","experimental_date","trial_id","block_id","pair_order","scenario_id","architecture_mode","network_condition","device_id","stimulus_id","stimulus_method","ground_truth_event","fault_class","network_latency_target_ms","network_jitter_target_ms","network_loss_target_pct","Tmax_ms","baseline_window_s","mq2_baseline","mq5_baseline","baseline_sd_mq2","baseline_sd_mq5","washout_duration_s","washout_verified","mq2_peak_raw","mq5_peak_raw","mq2_max_delta","mq5_max_delta","t_stimulus_us","t_threshold_us","t_decision_us","t_actuation_gpio_us","t_actuator_feedback_us","T_sensor_ms","I1_T_decision_ms","T_actuation_ms","I2_T_response_ms","predicted_state","I3_event_processed","I4_gpio_mitigation","I4_physical_mitigation","I5_trial_false_alarm","I6_invalid_rejected","I7_unsafe_cmd_rejected","cmd_reject_reason","t0_broker_ready_ns","t1_first_valid_telemetry_ns","I8_T_recovery_ms","ambient_temp_c","ambient_rh_pct","trial_valid","exclusion_reason","notes"
]


def test_schema_has_exact_53_fields_in_order():
    assert list(TRIAL_COLUMNS) == EXPECTED
    assert len(TRIAL_COLUMNS) == 53


def test_trial_record_rejects_unknown_exclusion_code():
    with pytest.raises(ValueError):
        TrialRecord({"trial_valid": 0, "exclusion_reason": "ERR_99_MADE_UP"})


def test_trial_record_requires_none_exclusion_for_valid_trial():
    with pytest.raises(ValueError):
        TrialRecord({"trial_valid": 1, "exclusion_reason": "ERR_01_BASELINE_UNSTABLE"})


def test_trial_record_defaults_physical_mitigation_to_na():
    record = TrialRecord({"trial_id": "T001", "trial_valid": 1, "exclusion_reason": "NONE"})
    assert record.to_mapping()["I4_physical_mitigation"] == "NA"
