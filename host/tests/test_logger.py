import csv

from host.logger import append_trial
from host.trial_schema import TRIAL_COLUMNS, TrialRecord


def test_append_trial_writes_one_header_and_one_53_field_row(tmp_path):
    path = tmp_path / "trials.csv"
    record = TrialRecord({
        "trial_id": "T001",
        "trial_valid": 1,
        "exclusion_reason": "NONE",
        "I2_T_response_ms": None,
    })
    append_trial(path, record)
    append_trial(path, TrialRecord({"trial_id": "T002", "trial_valid": 1, "exclusion_reason": "NONE"}))

    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows[0] == list(TRIAL_COLUMNS)
    assert len(rows) == 3
    assert len(rows[1]) == 53
    assert rows[1][TRIAL_COLUMNS.index("I2_T_response_ms")] == ""
    assert rows[1][TRIAL_COLUMNS.index("I4_physical_mitigation")] == "NA"
