from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class EspMetrics:
    T_sensor_ms: float | None
    I1_T_decision_ms: float | None
    T_actuation_ms: float | None
    I2_T_response_ms: float | None
    I3_event_processed: int
    I4_gpio_mitigation: int


def _positive_delta_ms(start: int | float | None, end: int | float | None) -> float | None:
    if not start or not end or end <= start:
        return None
    return (float(end) - float(start)) / 1000.0


def compute_esp_metrics(timestamps: Mapping[str, int | float | None], tmax_ms: float) -> EspMetrics:
    if tmax_ms <= 0:
        raise ValueError("tmax_ms must be positive")
    stim = timestamps.get("t_stimulus_us")
    threshold = timestamps.get("t_threshold_us")
    decision = timestamps.get("t_decision_us")
    actuation = timestamps.get("t_actuation_gpio_us")

    t_sensor = _positive_delta_ms(stim, threshold)
    t_decision = _positive_delta_ms(threshold, decision)
    valid_decision_chain = bool(threshold and decision and decision > threshold)
    t_actuation = _positive_delta_ms(decision, actuation) if valid_decision_chain else None

    decision_response = _positive_delta_ms(stim, decision)
    processed = int(decision_response is not None and decision_response <= tmax_ms)
    response = _positive_delta_ms(stim, actuation)
    success = int(response is not None and response <= tmax_ms)
    i2 = response if success else None
    return EspMetrics(t_sensor, t_decision, t_actuation, i2, processed, success)


def compute_i8(t0_broker_ready_ns: int | None, t1_first_valid_telemetry_ns: int | None) -> float | None:
    if not t0_broker_ready_ns or not t1_first_valid_telemetry_ns:
        return None
    if t1_first_valid_telemetry_ns < t0_broker_ready_ns:
        return None
    return (t1_first_valid_telemetry_ns - t0_broker_ready_ns) / 1_000_000.0
