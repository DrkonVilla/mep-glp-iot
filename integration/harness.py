from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Mapping

from host.metrics import compute_esp_metrics, compute_i8
from host.trial_schema import TrialRecord


@dataclass
class TrialHarness:
    base: Mapping[str, Any]
    _summary: dict[str, Any] | None = None
    _seen: set[str] = field(default_factory=set)
    _invalid_reason: str | None = None
    _latest_state: str | None = None
    _acks: list[dict[str, Any]] = field(default_factory=list)
    _saw_false_alarm: bool = False
    _invalid_rejected: bool = False
    _fault_class: str | None = None
    _unsafe_cmd_rejected: bool = False
    _cmd_reject_reason: str | None = None
    _t0_broker_ready_ns: int | None = None
    _t1_first_valid_telemetry_ns: int | None = None

    def __post_init__(self) -> None:
        self.base = dict(self.base)
        if not self.base.get("trial_id") or not self.base.get("device_id"):
            raise ValueError("trial_id and device_id are required")
        if not self.base.get("Tmax_ms"):
            raise ValueError("Tmax_ms is required")

    @property
    def summary_count(self) -> int:
        return 1 if self._summary is not None else 0


    def record_broker_recovery(self, t0_broker_ready_ns: int, t1_first_valid_telemetry_ns: int) -> None:
        recovery = compute_i8(t0_broker_ready_ns, t1_first_valid_telemetry_ns)
        if recovery is None:
            raise ValueError("recovery timestamps must be positive and ordered in one host clock domain")
        self._t0_broker_ready_ns = t0_broker_ready_ns
        self._t1_first_valid_telemetry_ns = t1_first_valid_telemetry_ns

    def _mark_corrupt(self) -> None:
        if self._invalid_reason is None:
            self._invalid_reason = "ERR_04_LOGGER_CORRUPTION"

    def ingest_serial_line(self, line: str) -> bool:
        try:
            event = json.loads(line)
        except (json.JSONDecodeError, TypeError):
            self._mark_corrupt()
            return False
        if not isinstance(event, dict) or not isinstance(event.get("event"), str):
            self._mark_corrupt()
            return False

        canonical = json.dumps(event, sort_keys=True, separators=(",", ":"))
        if canonical in self._seen:
            return False
        self._seen.add(canonical)

        device_id = event.get("device_id")
        trial_id = event.get("trial_id")
        if device_id not in (None, self.base["device_id"]) or trial_id not in (None, self.base["trial_id"]):
            self._mark_corrupt()
            return False

        kind = event["event"]
        if kind == "TRIAL_SUMMARY":
            if self._summary is not None:
                self._mark_corrupt()
                return False
            self._summary = event
            return True
        if kind == "TRIAL_STATE":
            self._latest_state = event.get("risk_level")
            if int(self.base.get("ground_truth_event") or 0) == 0 and self._latest_state in {"WARNING", "ALERT"}:
                self._saw_false_alarm = True
            return True
        if kind == "ACK":
            self._acks.append(event)
            if event.get("status") == "REJECTED":
                reason = event.get("reason")
                if reason == "ACTIVE_ALERT":
                    self._unsafe_cmd_rejected = True
                    self._cmd_reject_reason = "ACTIVE_ALERT"
                elif reason in {"MALFORMED_JSON", "MALFORMED_COMMAND", "INVALID_TARGET_STATE"}:
                    self._invalid_rejected = True
                    self._fault_class = "SW_PAYLOAD"
            return True
        if kind == "FAULT":
            code = event.get("code")
            if code in {"ESP32_UNEXPECTED_RESET", "UNEXPECTED_RESET"}:
                self._invalid_reason = "ERR_06_ESP32_UNEXPECTED_RESET"
            elif isinstance(code, str) and (code.startswith("SENSOR_") or code == "SW_PAYLOAD"):
                self._invalid_rejected = True
                self._fault_class = code
            return True
        # Unknown structured event is ignored, but cannot complete a trial.
        return False

    def finalize(self) -> TrialRecord:
        values = dict(self.base)
        summary = self._summary

        if summary is None:
            if self._invalid_reason is None:
                self._invalid_reason = "ERR_04_LOGGER_CORRUPTION"
        else:
            mapping = {
                "mq2_baseline": "mq2_baseline",
                "mq5_baseline": "mq5_baseline",
                "baseline_sd_mq2": "baseline_sd_mq2",
                "baseline_sd_mq5": "baseline_sd_mq5",
                "mq2_peak_raw": "mq2_peak_raw",
                "mq5_peak_raw": "mq5_peak_raw",
                "mq2_max_delta": "mq2_max_delta",
                "mq5_max_delta": "mq5_max_delta",
                "t_stimulus_us": "t_stimulus_us",
                "t_threshold_us": "t_threshold_us",
                "t_decision_us": "t_decision_us",
                "t_actuation_gpio_us": "t_actuation_gpio_us",
                "t_actuator_feedback_us": "t_actuator_feedback_us",
                "I4_gpio_mitigation": "I4_gpio_mitigation",
                "I4_physical_mitigation": "I4_physical_mitigation",
            }
            for source, target in mapping.items():
                if source in summary:
                    values[target] = summary[source]

            metrics = compute_esp_metrics(
                {
                    "t_stimulus_us": summary.get("t_stimulus_us"),
                    "t_threshold_us": summary.get("t_threshold_us"),
                    "t_decision_us": summary.get("t_decision_us"),
                    "t_actuation_gpio_us": summary.get("t_actuation_gpio_us"),
                },
                float(values["Tmax_ms"]),
            )
            values["T_sensor_ms"] = metrics.T_sensor_ms
            values["I1_T_decision_ms"] = metrics.I1_T_decision_ms
            values["T_actuation_ms"] = metrics.T_actuation_ms
            values["I2_T_response_ms"] = metrics.I2_T_response_ms
            # I4 is an endpoint of timely mitigation, not merely evidence that the GPIO
            # became active at some point. Derive it from the same-clock timestamps + Tmax.
            values["I4_gpio_mitigation"] = metrics.I4_gpio_mitigation
            values["I4_physical_mitigation"] = summary.get("I4_physical_mitigation", "NA")
            values["I3_event_processed"] = metrics.I3_event_processed
            values["predicted_state"] = self._latest_state or ("ALERT" if summary.get("t_decision_us") else None)

        scenario = str(values.get("scenario_id") or "")
        if scenario == "S0":
            values["I5_trial_false_alarm"] = int(self._saw_false_alarm)
        if scenario.startswith("S6") or self._invalid_rejected:
            values["I6_invalid_rejected"] = int(self._invalid_rejected)
            if self._fault_class is not None:
                values["fault_class"] = self._fault_class
        if scenario == "S7" or self._unsafe_cmd_rejected:
            values["I7_unsafe_cmd_rejected"] = int(self._unsafe_cmd_rejected)
            if self._cmd_reject_reason is not None:
                values["cmd_reject_reason"] = self._cmd_reject_reason
        if self._t0_broker_ready_ns is not None and self._t1_first_valid_telemetry_ns is not None:
            values["t0_broker_ready_ns"] = self._t0_broker_ready_ns
            values["t1_first_valid_telemetry_ns"] = self._t1_first_valid_telemetry_ns
            values["I8_T_recovery_ms"] = compute_i8(self._t0_broker_ready_ns, self._t1_first_valid_telemetry_ns)

        if self._invalid_reason is None:
            values["trial_valid"] = 1
            values["exclusion_reason"] = "NONE"
        else:
            values["trial_valid"] = 0
            values["exclusion_reason"] = self._invalid_reason

        return TrialRecord(values)
