from __future__ import annotations

import random
from typing import Any

from .mep_protocol import ExclusionCode
from .trial_schema import TrialRecord


def generate_counterbalanced_blocks(
    num_blocks: int,
    scenario: str,
    network_condition: str,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    if num_blocks <= 0:
        raise ValueError("num_blocks must be positive")
    rng = random.Random(seed)
    schedule: list[dict[str, Any]] = []
    trial_counter = 1

    # Restricted randomization: equal AB/BA as far as possible, shuffled by block.
    base_orders = ["A1_then_A2", "A2_then_A1"] * (num_blocks // 2)
    if num_blocks % 2:
        base_orders.append(rng.choice(["A1_then_A2", "A2_then_A1"]))
    rng.shuffle(base_orders)

    for block_index, order_label in enumerate(base_orders, start=1):
        order = (
            ["A1_CENTRALIZED", "A2_EDGE"]
            if order_label == "A1_then_A2"
            else ["A2_EDGE", "A1_CENTRALIZED"]
        )
        for arch in order:
            schedule.append(
                {
                    "trial_id": f"T{trial_counter:03d}",
                    "block_id": f"BLK{block_index:02d}",
                    "pair_order": order_label,
                    "scenario_id": scenario,
                    "architecture_mode": arch,
                    "network_condition": network_condition,
                }
            )
            trial_counter += 1
    return schedule


def invalidate_trial(record: TrialRecord, reason: str) -> TrialRecord:
    exclusion = ExclusionCode(reason)
    if exclusion is ExclusionCode.NONE:
        raise ValueError("invalidation requires a frozen non-NONE exclusion code")
    values = record.to_mapping()
    values["trial_valid"] = 0
    values["exclusion_reason"] = exclusion.value
    return TrialRecord(values)
