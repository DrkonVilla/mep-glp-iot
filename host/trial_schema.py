from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from .mep_protocol import ExclusionCode

TRIAL_COLUMNS = (
    "session_id","experimental_date","trial_id","block_id","pair_order","scenario_id","architecture_mode","network_condition","device_id","stimulus_id","stimulus_method","ground_truth_event","fault_class","network_latency_target_ms","network_jitter_target_ms","network_loss_target_pct","Tmax_ms","baseline_window_s","mq2_baseline","mq5_baseline","baseline_sd_mq2","baseline_sd_mq5","washout_duration_s","washout_verified","mq2_peak_raw","mq5_peak_raw","mq2_max_delta","mq5_max_delta","t_stimulus_us","t_threshold_us","t_decision_us","t_actuation_gpio_us","t_actuator_feedback_us","T_sensor_ms","I1_T_decision_ms","T_actuation_ms","I2_T_response_ms","predicted_state","I3_event_processed","I4_gpio_mitigation","I4_physical_mitigation","I5_trial_false_alarm","I6_invalid_rejected","I7_unsafe_cmd_rejected","cmd_reject_reason","t0_broker_ready_ns","t1_first_valid_telemetry_ns","I8_T_recovery_ms","ambient_temp_c","ambient_rh_pct","trial_valid","exclusion_reason","notes"
)


@dataclass
class TrialRecord:
    values: dict[str, Any]

    def __init__(self, values: Mapping[str, Any] | None = None):
        incoming = dict(values or {})
        unknown = set(incoming) - set(TRIAL_COLUMNS)
        if unknown:
            raise ValueError(f"unknown trial fields: {sorted(unknown)}")
        data = {column: None for column in TRIAL_COLUMNS}
        data.update(incoming)
        if data["I4_physical_mitigation"] is None:
            data["I4_physical_mitigation"] = "NA"
        if data["trial_valid"] is None:
            data["trial_valid"] = 1
        if data["exclusion_reason"] is None:
            data["exclusion_reason"] = ExclusionCode.NONE.value

        try:
            exclusion = ExclusionCode(data["exclusion_reason"])
        except ValueError as exc:
            raise ValueError("invalid exclusion_reason") from exc

        valid = int(data["trial_valid"])
        if valid not in (0, 1):
            raise ValueError("trial_valid must be 0 or 1")
        if valid == 1 and exclusion is not ExclusionCode.NONE:
            raise ValueError("valid trial must use exclusion_reason=NONE")
        if valid == 0 and exclusion is ExclusionCode.NONE:
            raise ValueError("invalid trial requires a frozen exclusion code")
        data["trial_valid"] = valid
        self.values = data

    def to_mapping(self) -> dict[str, Any]:
        return dict(self.values)
