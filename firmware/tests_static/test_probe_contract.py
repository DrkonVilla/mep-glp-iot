from pathlib import Path

MAIN = Path(__file__).resolve().parents[1] / "src" / "main.cpp"


def test_firmware_answers_preflight_ping_on_config_topic():
    text = MAIN.read_text(encoding="utf-8")
    assert 'strcmp(cmd, "PING_RTT") == 0' in text
    assert 'const uint32_t seq = doc["seq"] | 0U;' in text
    assert 'publishAck(seq, "ACCEPTED", "PING_RTT")' in text
