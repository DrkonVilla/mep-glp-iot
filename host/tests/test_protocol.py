import pytest

from host.mep_protocol import (
    ArchitectureMode,
    RiskLevel,
    ExclusionCode,
    evaluate_risk,
    topic_telemetry,
    topic_status,
    topic_alert,
    topic_command,
    topic_ack,
    topic_config,
    TELEMETRY_QOS,
    COMMAND_QOS,
    ACK_QOS,
    STATUS_QOS,
)

@pytest.mark.parametrize(
    "mq2,mq5,expected",
    [
        (149.999, 0.0, RiskLevel.NORMAL),
        (150.0, 0.0, RiskLevel.WARNING),
        (399.999, 0.0, RiskLevel.WARNING),
        (400.0, 0.0, RiskLevel.ALERT),
        (0.0, 149.999, RiskLevel.NORMAL),
        (0.0, 150.0, RiskLevel.WARNING),
        (0.0, 399.999, RiskLevel.WARNING),
        (0.0, 400.0, RiskLevel.ALERT),
    ],
)
def test_risk_boundaries(mq2, mq5, expected):
    assert evaluate_risk(mq2, mq5) is expected


def test_topics_and_qos_are_frozen():
    device = "esp32-01"
    assert topic_telemetry(device) == "glp/esp32-01/telemetry"
    assert topic_status(device) == "glp/esp32-01/status"
    assert topic_alert(device) == "glp/esp32-01/alert"
    assert topic_command(device) == "glp/esp32-01/command"
    assert topic_ack(device) == "glp/esp32-01/ack"
    assert topic_config(device) == "glp/esp32-01/config"
    assert TELEMETRY_QOS == 0
    assert COMMAND_QOS == 1
    assert ACK_QOS == 1
    assert STATUS_QOS == 1


def test_architecture_modes_are_exact():
    assert ArchitectureMode.A1_CENTRALIZED.value == "A1_CENTRALIZED"
    assert ArchitectureMode.A2_EDGE.value == "A2_EDGE"


def test_exclusion_codes_are_frozen():
    assert [x.value for x in ExclusionCode] == [
        "NONE",
        "ERR_01_BASELINE_UNSTABLE",
        "ERR_02_RIG_MECHANICAL_FAULT",
        "ERR_03_STIMULUS_DISPATCH_FAIL",
        "ERR_04_LOGGER_CORRUPTION",
        "ERR_05_NETEM_MISMATCH",
        "ERR_06_ESP32_UNEXPECTED_RESET",
    ]
