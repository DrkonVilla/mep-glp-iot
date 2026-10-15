from __future__ import annotations

import csv
from pathlib import Path

from .trial_schema import TRIAL_COLUMNS, TrialRecord


def _serialize(value):
    if value is None:
        return ""
    return value


def append_trial(path: str | Path, record: TrialRecord) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists() and path.stat().st_size > 0
    row = record.to_mapping()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TRIAL_COLUMNS, extrasaction="raise")
        if not exists:
            writer.writeheader()
        writer.writerow({k: _serialize(row[k]) for k in TRIAL_COLUMNS})
