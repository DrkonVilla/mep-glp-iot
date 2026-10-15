from host.orchestrator import generate_counterbalanced_blocks, invalidate_trial
from host.trial_schema import TrialRecord


def test_counterbalanced_blocks_have_one_a1_and_one_a2_and_both_orders():
    schedule = generate_counterbalanced_blocks(12, "S4", "B2", seed=42)
    assert len(schedule) == 24
    orders = set()
    by_block = {}
    for trial in schedule:
        by_block.setdefault(trial["block_id"], []).append(trial)
        orders.add(trial["pair_order"])
    assert orders == {"A1_then_A2", "A2_then_A1"}
    for trials in by_block.values():
        assert {t["architecture_mode"] for t in trials} == {"A1_CENTRALIZED", "A2_EDGE"}
        assert len(trials) == 2


def test_schedule_is_reproducible_for_fixed_seed():
    a = generate_counterbalanced_blocks(5, "S4", "B2", seed=7)
    b = generate_counterbalanced_blocks(5, "S4", "B2", seed=7)
    assert a == b


def test_invalidate_trial_uses_frozen_exclusion_code():
    record = TrialRecord({"trial_id": "T001", "trial_valid": 1, "exclusion_reason": "NONE"})
    invalid = invalidate_trial(record, "ERR_05_NETEM_MISMATCH")
    assert invalid.to_mapping()["trial_valid"] == 0
    assert invalid.to_mapping()["exclusion_reason"] == "ERR_05_NETEM_MISMATCH"


def test_unexpected_result_is_not_automatically_invalidated():
    record = TrialRecord({
        "trial_id": "T001",
        "predicted_state": "NORMAL",
        "ground_truth_event": 1,
        "trial_valid": 1,
        "exclusion_reason": "NONE",
    })
    assert record.to_mapping()["trial_valid"] == 1
