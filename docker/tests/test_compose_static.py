from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "docker" / "docker-compose.yml"


def load_compose():
    return yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))


def test_compose_exposes_only_proxy_on_host_1883_and_emqx_on_1884():
    data = load_compose()
    services = data["services"]
    assert "1883:1883" in services["network-impairment-proxy"]["ports"]
    assert "1884:1883" in services["emqx"]["ports"]
    assert "18083:18083" in services["emqx"]["ports"]
    assert "1883:1883" not in services["emqx"].get("ports", [])


def test_proxy_has_net_admin_and_forwards_to_internal_emqx():
    data = load_compose()
    proxy = data["services"]["network-impairment-proxy"]
    assert "NET_ADMIN" in proxy["cap_add"]
    assert proxy["container_name"] == "mep_net_proxy"
    assert proxy["environment"]["TARGET_HOST"] == "emqx"
    assert proxy["environment"]["TARGET_PORT"] == "1883"


def test_decision_service_uses_internal_emqx_not_host_proxy():
    data = load_compose()
    decision = data["services"]["decision-service"]
    assert decision["container_name"] == "mep_decision_service"
    assert decision["environment"]["MQTT_HOST"] == "emqx"
    assert decision["environment"]["MQTT_PORT"] == "1883"


def test_all_services_share_glp_net():
    data = load_compose()
    for name in ("emqx", "network-impairment-proxy", "decision-service"):
        assert "glp_net" in data["services"][name]["networks"]
