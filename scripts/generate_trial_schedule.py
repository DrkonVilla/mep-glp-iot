"""CLI script to generate pre-pilot and experiment schedules.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from host.trial_generator import generate_schedule, export_schedule_csv


def main():
    parser = argparse.ArgumentParser(description="Generate counterbalanced trial schedules for MEP GLP-IoT")
    parser.add_argument("--prepilot-reps", type=int, default=5, help="Reps per condition in prepilot (default: 5 -> 30 trials)")
    parser.add_argument("--experiment-reps", type=int, default=30, help="Reps per condition in experiment (default: 30 -> 180 trials)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    args = parser.parse_args()

    config_dir = PROJECT_ROOT / "config"
    config_dir.mkdir(parents=True, exist_ok=True)

    # 1. Prepilot schedule
    prepilot_sched = generate_schedule("prepilot", repetitions_per_cell=args.prepilot_reps, seed=args.seed)
    prepilot_path = config_dir / "trial_schedule_prepilot.csv"
    export_schedule_csv(prepilot_sched, prepilot_path)
    print(f"[+] Generated Pre-Pilot schedule: {len(prepilot_sched)} trials -> {prepilot_path}")

    # 2. Main experiment schedule
    exp_sched = generate_schedule("experiment", repetitions_per_cell=args.experiment_reps, seed=args.seed + 1)
    exp_path = config_dir / "trial_schedule_experiment.csv"
    export_schedule_csv(exp_sched, exp_path)
    print(f"[+] Generated Experiment schedule: {len(exp_sched)} trials -> {exp_path}")


if __name__ == "__main__":
    main()
