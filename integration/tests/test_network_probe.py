import pytest
from integration.network_probe import ProbeAccumulator, ProbeResult, verify_condition


def test_probe_matches_sequences_and_computes_mean_rtt_and_loss():
    p = ProbeAccumulator()
    p.sent(1, 1_000_000_000)
    p.sent(2, 2_000_000_000)
    p.sent(3, 3_000_000_000)
    assert p.ack(1, 1_100_000_000) is True
    assert p.ack(3, 3_300_000_000) is True
    result = p.result()
    assert result.sent == 3
    assert result.received == 2
    assert result.loss_pct == pytest.approx(100 / 3)
    assert result.rtt_ms == 200.0


def test_duplicate_and_unknown_ack_are_ignored():
    p = ProbeAccumulator()
    p.sent(7, 10)
    assert p.ack(7, 20) is True
    assert p.ack(7, 30) is False
    assert p.ack(99, 30) is False
    result = p.result()
    assert result.sent == 1
    assert result.received == 1


def test_timeout_accounting_is_implicit_in_unreceived_sequences():
    p = ProbeAccumulator()
    for i in range(10):
        p.sent(i, i * 100)
    for i in range(6):
        p.ack(i, i * 100 + 50)
    result = p.result()
    assert result.sent == 10
    assert result.received == 6
    assert result.loss_pct == 40.0


def test_empty_probe_has_no_invented_rtt():
    result = ProbeAccumulator().result()
    assert result.rtt_ms is None
    assert result.sent == 0
    assert result.received == 0
    assert result.loss_pct == 0.0


def test_verify_b2_rejects_absent_latency_and_accepts_observed_impairment():
    configured = {"delay_ms": 200, "jitter_ms": 50, "loss_pct": 10, "min_observed_rtt_ms": 120}
    assert verify_condition(configured, ProbeResult(rtt_ms=5.0, sent=10, received=10, loss_pct=0.0)) is False
    assert verify_condition(configured, ProbeResult(rtt_ms=180.0, sent=10, received=9, loss_pct=10.0)) is True


def test_verify_condition_rejects_zero_delivery():
    configured = {"delay_ms": 200, "jitter_ms": 50, "loss_pct": 10}
    assert verify_condition(configured, ProbeResult(rtt_ms=None, sent=10, received=0, loss_pct=100.0)) is False
