from enum import Enum

WARNING_THRESHOLD = 150.0
ALERT_THRESHOLD = 400.0
TELEMETRY_QOS = 0
COMMAND_QOS = 1
ACK_QOS = 1
STATUS_QOS = 1


class RiskLevel(str, Enum):
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    ALERT = "ALERT"


class ArchitectureMode(str, Enum):
    A1_CENTRALIZED = "A1_CENTRALIZED"
    A2_EDGE = "A2_EDGE"


class ExclusionCode(str, Enum):
    NONE = "NONE"
    ERR_01_BASELINE_UNSTABLE = "ERR_01_BASELINE_UNSTABLE"
    ERR_02_RIG_MECHANICAL_FAULT = "ERR_02_RIG_MECHANICAL_FAULT"
    ERR_03_STIMULUS_DISPATCH_FAIL = "ERR_03_STIMULUS_DISPATCH_FAIL"
    ERR_04_LOGGER_CORRUPTION = "ERR_04_LOGGER_CORRUPTION"
    ERR_05_NETEM_MISMATCH = "ERR_05_NETEM_MISMATCH"
    ERR_06_ESP32_UNEXPECTED_RESET = "ERR_06_ESP32_UNEXPECTED_RESET"


def evaluate_risk(delta_mq2: float, delta_mq5: float) -> RiskLevel:
    max_delta = max(float(delta_mq2), float(delta_mq5))
    if max_delta >= ALERT_THRESHOLD:
        return RiskLevel.ALERT
    if max_delta >= WARNING_THRESHOLD:
        return RiskLevel.WARNING
    return RiskLevel.NORMAL


def _topic(device_id: str, suffix: str) -> str:
    if not device_id or "/" in device_id:
        raise ValueError("device_id must be a non-empty MQTT topic segment")
    return f"glp/{device_id}/{suffix}"


def topic_telemetry(device_id: str) -> str:
    return _topic(device_id, "telemetry")


def topic_status(device_id: str) -> str:
    return _topic(device_id, "status")


def topic_alert(device_id: str) -> str:
    return _topic(device_id, "alert")


def topic_command(device_id: str) -> str:
    return _topic(device_id, "command")


def topic_ack(device_id: str) -> str:
    return _topic(device_id, "ack")


def topic_config(device_id: str) -> str:
    return _topic(device_id, "config")
