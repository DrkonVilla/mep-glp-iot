from docker.scripts.smoke_test import default_targets, select_targets


def test_default_targets_keep_proxy_and_direct_paths_separate():
    targets = default_targets()
    assert targets["proxy"] == ("127.0.0.1", 1883)
    assert targets["direct"] == ("127.0.0.1", 1884)


def test_select_targets_can_limit_to_one_path():
    assert select_targets("proxy") == {"proxy": ("127.0.0.1", 1883)}
    assert select_targets("direct") == {"direct": ("127.0.0.1", 1884)}
    assert set(select_targets("both")) == {"proxy", "direct"}


def test_smoke_on_connect_accepts_paho_v2_success_reason_code():
    from unittest.mock import MagicMock, patch
    from paho.mqtt.packettypes import PacketTypes
    from paho.mqtt.reasoncodes import ReasonCode
    from docker.scripts.smoke_test import mqtt_roundtrip

    mock_client = MagicMock()
    with patch("paho.mqtt.client.Client", return_value=mock_client):
        def fake_connect(*args, **kwargs):
            rc = ReasonCode(PacketTypes.CONNACK, "Success")
            mock_client.on_connect(mock_client, None, {}, rc, None)

        mock_client.connect.side_effect = fake_connect
        # Mock publish to simulate immediate completion
        pub_info = MagicMock()
        mock_client.publish.return_value = pub_info

        # Simulate incoming echo message on publish
        def fake_publish(topic, payload, qos=1):
            msg = MagicMock()
            msg.payload = payload.encode("utf-8") if isinstance(payload, str) else payload
            mock_client.on_message(mock_client, None, msg)
            return pub_info

        mock_client.publish.side_effect = fake_publish

        rtt = mqtt_roundtrip("127.0.0.1", 1883, timeout_s=0.5)
        assert rtt >= 0.0
        assert mock_client.subscribe.called


def test_smoke_on_connect_handles_paho_v2_failure_reason_code():
    import pytest
    from unittest.mock import MagicMock, patch
    from paho.mqtt.packettypes import PacketTypes
    from paho.mqtt.reasoncodes import ReasonCode
    from docker.scripts.smoke_test import mqtt_roundtrip

    mock_client = MagicMock()
    with patch("paho.mqtt.client.Client", return_value=mock_client):
        def fake_connect(*args, **kwargs):
            rc = ReasonCode(PacketTypes.CONNACK, "Server unavailable")
            mock_client.on_connect(mock_client, None, {}, rc, None)

        mock_client.connect.side_effect = fake_connect
        with pytest.raises(TimeoutError, match="MQTT connect timeout"):
            mqtt_roundtrip("127.0.0.1", 1883, timeout_s=0.1)
        assert not mock_client.subscribe.called

