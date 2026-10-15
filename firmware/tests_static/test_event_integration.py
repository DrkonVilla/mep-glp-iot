from pathlib import Path

MAIN = Path(__file__).resolve().parents[1] / "src" / "main.cpp"


def test_main_emits_structured_trial_summary_and_state_events():
    text = MAIN.read_text(encoding="utf-8")
    assert '#include "event_log.h"' in text
    assert 'serializeTrialSummary' in text
    assert 'serializeTrialState' in text
    assert 'Serial.println' in text


def test_firmware_source_never_reports_ppm():
    src = "\n".join(p.read_text(encoding="utf-8") for p in (MAIN.parent).glob("*.cpp"))
    assert "ppm" not in src.lower()
