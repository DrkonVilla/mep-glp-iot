"""Trial ID and Counterbalanced Schedule Generator for MEP GLP-IoT.

Adheres strictly to Entregable 4 conventions:
  Pre-pilot:   P01_A{1|2}_B{1|2|3}_R{01..10}
  Experiment:  EXP_A{1|2}_B{1|2|3}_R{01..50}
  Satellite:   SAT_S{0|5|6|7}_A{1|2}_B{1|2|3}_R{01..10}
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import random
import re
from typing import Any, Dict, List, Literal, Sequence

TRIAL_ID_PATTERN = re.compile(
    r"^(P\d{2}|EXP|SAT_S\d)_(A1|A2)_(B1|B2|B3)_R(\d{2})$"
)


def validate_trial_id(trial_id: str) -> bool:
    """Verify that trial_id conforms strictly to the standardized nomenclature."""
    return bool(TRIAL_ID_PATTERN.match(trial_id))


@dataclass(frozen=True)
class TrialSpecification:
    trial_id: str
    phase: str
    block_id: str
    pair_order: str
    architecture: str
    network_condition: str
    repetition: int
    scenario_id: str


def generate_schedule(
    phase: Literal["prepilot", "experiment"],
    repetitions_per_cell: int = 5,
    seed: int = 42,
    scenario_id: str = "S1",
) -> List[TrialSpecification]:
    """Generate counterbalanced blocks for the 2x3 factorial design: {A1, A2} x {B1, B2, B3}.
    
    Pairs A1 and A2 under identical network conditions, alternating orders (AB vs BA)
    to eliminate temporal drift and sensor fatigue biases.
    """
    rng = random.Random(seed)
    schedule: List[TrialSpecification] = []
    prefix = "P01" if phase == "prepilot" else "EXP"

    # For each network condition, generate paired blocks
    block_counter = 1
    repetition_counters = {
        ("A1", "B1"): 0, ("A2", "B1"): 0,
        ("A1", "B2"): 0, ("A2", "B2"): 0,
        ("A1", "B3"): 0, ("A2", "B3"): 0,
    }

    # Interleave network conditions or balance them in blocks
    network_conditions = ["B1", "B2", "B3"]

    for rep in range(1, repetitions_per_cell + 1):
        # Shuffle network conditions for this super-block
        net_order = list(network_conditions)
        rng.shuffle(net_order)

        for net in net_order:
            block_id = f"BLK_{block_counter:03d}"
            # Alternate pair order between blocks to counterbalance order effects
            pair_order = "A1_then_A2" if (block_counter % 2 == 1) else "A2_then_A1"
            archs = ["A1_CENTRALIZED", "A2_EDGE"] if pair_order == "A1_then_A2" else ["A2_EDGE", "A1_CENTRALIZED"]

            for arch in archs:
                arch_code = "A1" if "A1" in arch else "A2"
                repetition_counters[(arch_code, net)] += 1
                curr_rep = repetition_counters[(arch_code, net)]
                tid = f"{prefix}_{arch_code}_{net}_R{curr_rep:02d}"

                schedule.append(
                    TrialSpecification(
                        trial_id=tid,
                        phase=phase,
                        block_id=block_id,
                        pair_order=pair_order,
                        architecture=arch,
                        network_condition=net,
                        repetition=curr_rep,
                        scenario_id=scenario_id,
                    )
                )
            block_counter += 1

    return schedule


def export_schedule_csv(schedule: Sequence[TrialSpecification], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "trial_id", "phase", "block_id", "pair_order", "architecture",
            "network_condition", "repetition", "scenario_id"
        ])
        for spec in schedule:
            writer.writerow([
                spec.trial_id, spec.phase, spec.block_id, spec.pair_order,
                spec.architecture, spec.network_condition, spec.repetition, spec.scenario_id
            ])
