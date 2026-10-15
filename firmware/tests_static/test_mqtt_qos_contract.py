from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "src" / "main.cpp").read_text(encoding="utf-8")
PIO = (ROOT / "platformio.ini").read_text(encoding="utf-8")


def test_firmware_uses_qos_capable_mqtt_library():
    assert "256dpi/MQTT" in PIO
    assert "PubSubClient" not in PIO
    assert "#include <MQTT.h>" in SOURCE
    assert "PubSubClient" not in SOURCE


def test_ack_and_status_publish_qos1_but_telemetry_qos0():
    assert 'mqttClient.publish(topic.c_str(), payload.c_str(), false, 1)' in SOURCE
    assert 'mqttClient.publish(statusTopic.c_str(), "{\\"online\\":true}", true, 1)' in SOURCE
    assert 'mqttClient.publish(topic.c_str(), buffer, static_cast<int>(len), false, 0)' in SOURCE
    assert 'mqttClient.setWill(statusTopic.c_str(), "{\\"online\\":false}", true, 1)' in SOURCE
