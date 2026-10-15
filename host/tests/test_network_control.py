import subprocess
from unittest.mock import patch
import pytest

from host.network_control import NetworkController


def completed(stdout=""):
    return subprocess.CompletedProcess(args=[], returncode=0, stdout=stdout, stderr="")


def test_b1_discovers_default_interface_and_deletes_qdisc_idempotently():
    ctl = NetworkController(container="mep_net_proxy")
    with patch("host.network_control.subprocess.run") as run:
        run.side_effect = [
            completed("eth0\n"),
            completed(""),
        ]
        ctl.set_b1_normal()
    assert run.call_args_list[0].args[0] == ["docker", "exec", "mep_net_proxy", "sh", "-lc", "ip route show default | awk '{print $5; exit}'"]
    assert run.call_args_list[1].args[0] == ["docker", "exec", "mep_net_proxy", "tc", "qdisc", "del", "dev", "eth0", "root"]


def test_b2_builds_exact_tc_netem_command():
    ctl = NetworkController(container="mep_net_proxy")
    with patch("host.network_control.subprocess.run") as run:
        run.side_effect = [completed("eth0\n"), completed("")]
        ctl.set_b2_degraded(delay_ms=200, jitter_ms=50, loss_pct=10)
    assert run.call_args_list[1].args[0] == [
        "docker", "exec", "mep_net_proxy", "tc", "qdisc", "replace", "dev", "eth0", "root",
        "netem", "delay", "200ms", "50ms", "distribution", "normal", "loss", "10%"
    ]


def test_b3_and_restore_proxy_use_pause_unpause():
    ctl = NetworkController(container="mep_net_proxy")
    with patch("host.network_control.subprocess.run", return_value=completed("")) as run:
        ctl.set_b3_offline()
        ctl.restore_proxy()
    assert run.call_args_list[0].args[0] == ["docker", "pause", "mep_net_proxy"]
    assert run.call_args_list[1].args[0] == ["docker", "unpause", "mep_net_proxy"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"delay_ms": -1, "jitter_ms": 0, "loss_pct": 0},
        {"delay_ms": 1, "jitter_ms": -1, "loss_pct": 0},
        {"delay_ms": 1, "jitter_ms": 0, "loss_pct": -0.1},
        {"delay_ms": 1, "jitter_ms": 0, "loss_pct": 100.1},
    ],
)
def test_b2_rejects_invalid_parameters(kwargs):
    ctl = NetworkController()
    with pytest.raises(ValueError):
        ctl.set_b2_degraded(**kwargs)


def test_missing_container_is_reported():
    ctl = NetworkController(container="missing")
    err = subprocess.CalledProcessError(1, ["docker"])
    with patch("host.network_control.subprocess.run", side_effect=err):
        with pytest.raises(RuntimeError, match="Docker command failed"):
            ctl.inspect_qdisc()
