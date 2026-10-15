from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "src" / "main.cpp").read_text(encoding="utf-8")


def test_a1_and_a2_emit_state_event_on_any_risk_level_change():
    assert SOURCE.count("const RiskLevel previousRisk = gRiskLevel;") >= 2
    assert SOURCE.count("if (gRiskLevel != previousRisk)") >= 2
    assert SOURCE.count("emitStateEvent();") >= 4
