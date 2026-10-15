from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "src" / "main.cpp").read_text(encoding="utf-8")


def test_main_uses_control_policy_for_config_end_and_stimulus():
    assert '#include "control_policy.h"' in SOURCE
    assert "canConfigureTrial(gFsm.state())" in SOURCE
    assert "parseArchModeText" in SOURCE
    assert "canEndTrial(gFsm.state())" in SOURCE
    assert "canAcceptStimulus(gFsm.state())" in SOURCE


def test_rejected_premature_stimulus_clears_isr_latch():
    assert "gStimulusIsrUs = 0" in SOURCE
    assert "if (stimulusNow && !canAcceptStimulus(gFsm.state()))" in SOURCE


def test_command_sequence_is_reserved_when_queue_accepts_command():
    marker = "gLastAcceptedCommandSeq = envelope.seq;"
    assert marker in SOURCE
    assert SOURCE.index(marker) < SOURCE.index('publishAck(envelope.seq, "ACCEPTED", "COMMAND_QUEUED")')
