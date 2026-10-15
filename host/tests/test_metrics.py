from host.metrics import compute_esp_metrics, compute_i8


def ts(**overrides):
    base = {
        "t_stimulus_us": 1_000_000,
        "t_threshold_us": 1_200_000,
        "t_decision_us": 1_250_000,
        "t_actuation_gpio_us": 1_400_000,
    }
    base.update(overrides)
    return base


def test_successful_actuation_within_tmax():
    m = compute_esp_metrics(ts(), 1000.0)
    assert m.T_sensor_ms == 200.0
    assert m.I1_T_decision_ms == 50.0
    assert m.T_actuation_ms == 150.0
    assert m.I2_T_response_ms == 400.0
    assert m.I4_gpio_mitigation == 1


def test_actuation_after_tmax_is_failure_and_i2_is_na():
    m = compute_esp_metrics(ts(t_actuation_gpio_us=3_000_000), 1000.0)
    assert m.I4_gpio_mitigation == 0
    assert m.I2_T_response_ms is None


def test_no_actuation_is_failure_without_fabricated_latency():
    m = compute_esp_metrics(ts(t_actuation_gpio_us=0), 1000.0)
    assert m.I4_gpio_mitigation == 0
    assert m.I2_T_response_ms is None


def test_missing_stimulus_makes_end_to_end_metric_ineligible():
    m = compute_esp_metrics(ts(t_stimulus_us=0), 1000.0)
    assert m.T_sensor_ms is None
    assert m.I2_T_response_ms is None


def test_out_of_order_timestamps_do_not_create_negative_metrics():
    m = compute_esp_metrics(ts(t_threshold_us=900_000, t_decision_us=800_000), 1000.0)
    assert m.T_sensor_ms is None
    assert m.I1_T_decision_ms is None
    assert m.T_actuation_ms is None
    assert m.I2_T_response_ms == 400.0


def test_i8_uses_positive_host_monotonic_difference():
    assert compute_i8(1_000_000_000, 1_125_000_000) == 125.0


def test_i8_rejects_missing_or_backwards_timestamps():
    assert compute_i8(0, 2) is None
    assert compute_i8(10, 9) is None


def test_i3_requires_decision_within_tmax_from_stimulus():
    timely = compute_esp_metrics(ts(t_decision_us=1_800_000), 1000.0)
    late = compute_esp_metrics(ts(t_decision_us=2_100_000, t_actuation_gpio_us=0), 1000.0)
    assert timely.I3_event_processed == 1
    assert late.I3_event_processed == 0


def test_i3_is_ineligible_without_stimulus_or_decision():
    assert compute_esp_metrics(ts(t_stimulus_us=0), 1000.0).I3_event_processed == 0
    assert compute_esp_metrics(ts(t_decision_us=0), 1000.0).I3_event_processed == 0
