from pathlib import Path

MAIN = Path(__file__).resolve().parents[1] / "src" / "main.cpp"


def source():
    return MAIN.read_text(encoding="utf-8")


def function_body(text: str, signature: str) -> str:
    start = text.index(signature)
    brace = text.index('{', start)
    depth = 0
    for i in range(brace, len(text)):
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    raise AssertionError(f'unclosed function: {signature}')


def test_dual_core_tasks_are_pinned_as_designed():
    text = source()
    assert 'xTaskCreatePinnedToCore(sensorTask' in text
    assert 'xTaskCreatePinnedToCore(commTask' in text
    assert 'SENSOR_CORE = 1' in text
    assert 'COMM_CORE = 0' in text


def test_sensor_task_has_no_mqtt_connect_loop():
    text = source()
    sensor = function_body(text, 'void sensorTask')
    assert '.connect(' not in sensor
    assert 'mqttClient.loop()' not in sensor
    assert 'computeRiskFromDeltas' in sensor


def test_stimulus_isr_only_sets_timestamp_and_flag():
    text = source()
    isr = function_body(text, 'void IRAM_ATTR stimulusIsr')
    assert 'esp_timer_get_time()' in isr
    assert 'Serial' not in isr
    assert 'publish' not in isr
    assert 'digitalWrite' not in isr


def test_telemetry_uses_proxy_endpoint_and_direct_port_is_not_firmware_default():
    text = source()
    assert 'MQTT_PORT = 1883' in text
    assert '1884' not in text
