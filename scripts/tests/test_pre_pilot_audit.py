from pathlib import Path

from scripts.prepilot_audit import (
    AuditStatus,
    audit_a1_a2_rule_parity,
    audit_automatic_csv_row,
    audit_i4_semantics,
    audit_no_ppm_fields,
    build_audit,
    render_markdown,
)


ROOT = Path(__file__).resolve().parents[2]


def test_rule_parity_check_exercises_boundaries():
    item = audit_a1_a2_rule_parity()
    assert item.status is AuditStatus.PASS
    assert item.criterion_id == 1


def test_automatic_csv_row_is_a_real_write_read_round_trip(tmp_path):
    item = audit_automatic_csv_row(tmp_path)
    assert item.status is AuditStatus.PASS
    assert item.criterion_id == 3
    assert (tmp_path / "audit_trial.csv").exists()


def test_i4_semantics_preserve_physical_na_without_fan_feedback():
    item = audit_i4_semantics()
    assert item.status is AuditStatus.PASS
    assert "NA" in item.evidence


def test_no_ppm_field_check_scans_frozen_trial_schema():
    item = audit_no_ppm_fields()
    assert item.status is AuditStatus.PASS
    assert "ppm" not in item.evidence.lower()


def test_build_audit_always_returns_all_eight_exit_criteria(tmp_path):
    items = build_audit(ROOT, tmp_path=tmp_path, live=False)
    assert [item.criterion_id for item in items] == list(range(1, 9))
    assert all(item.status in AuditStatus for item in items)
    # Live broker/network criteria must not be falsely promoted to PASS in static mode.
    assert items[1].status is AuditStatus.BLOCKED_BY_HARDWARE
    assert items[3].status is AuditStatus.BLOCKED_BY_HARDWARE
    assert items[4].status is AuditStatus.BLOCKED_BY_HARDWARE


def test_markdown_report_distinguishes_pass_blocked_and_fail():
    items = build_audit(ROOT, live=False)
    report = render_markdown(items)
    assert "PASS" in report
    assert "BLOCKED_BY_HARDWARE" in report
    assert "Criterio 1" in report
    assert "Criterio 8" in report


def test_cli_runs_directly_from_project_root_and_writes_report(tmp_path):
    import subprocess
    import sys

    output = tmp_path / "report.md"
    result = subprocess.run(
        [sys.executable, "scripts/prepilot_audit.py", "--output", str(output)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert output.exists()
    assert "Criterio 8" in output.read_text(encoding="utf-8")


def test_same_clock_audit_follows_timing_module_not_variable_spelling_in_main():
    from scripts.prepilot_audit import audit_same_clock_timing

    item = audit_same_clock_timing(ROOT)
    assert item.status is AuditStatus.PASS
