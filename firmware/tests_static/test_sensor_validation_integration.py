from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "src" / "main.cpp").read_text(encoding="utf-8")


def test_sensor_task_rejects_invalid_samples_before_risk_evaluation():
    assert '#include "sensor_validation.h"' in SOURCE
    assert "SensorFaultDetector gSensorFaultDetector" in SOURCE
    fault_pos = SOURCE.index("gSensorFaultDetector.update(raw2, raw5)")
    risk_pos = SOURCE.index("computeRiskFromDeltas(d2, d5)")
    assert fault_pos < risk_pos
    assert "serializeFault(MEP_DEVICE_ID, currentTrialIdString(), sensorFaultName(sensorFault))" in SOURCE
