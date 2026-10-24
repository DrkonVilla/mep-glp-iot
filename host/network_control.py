from __future__ import annotations

import subprocess
from dataclasses import dataclass


@dataclass
class NetworkController:
    container: str = "mep_net_proxy"

    def _run(self, cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(cmd, check=check, capture_output=True, text=True)
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            raise RuntimeError(f"Docker command failed: {' '.join(cmd)}") from exc

    def _interface(self) -> str:
        result = self._run([
            "docker", "exec", self.container, "sh", "-lc",
            "ip route show default | awk '{print $5; exit}'",
        ])
        iface = result.stdout.strip()
        if not iface:
            raise RuntimeError("Could not determine proxy egress interface")
        return iface

    def set_b1_normal(self) -> None:
        iface = self._interface()
        cmd = ["docker", "exec", self.container, "tc", "qdisc", "del", "dev", iface, "root"]
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError:
            # No existing qdisc is an acceptable idempotent B1 state.
            pass
        except FileNotFoundError as exc:
            raise RuntimeError(f"Docker command failed: {' '.join(cmd)}") from exc

    def set_b2_degraded(self, delay_ms: float, jitter_ms: float, loss_pct: float) -> None:
        if delay_ms < 0 or jitter_ms < 0 or not (0 <= loss_pct <= 100):
            raise ValueError("delay/jitter must be >=0 and loss_pct must be in 0..100")
        iface = self._interface()
        cmd = [
            "docker", "exec", self.container,
            "tc", "qdisc", "replace", "dev", iface, "root",
            "netem", "delay", f"{delay_ms:g}ms", f"{jitter_ms:g}ms",
            "distribution", "normal", "loss", f"{loss_pct:g}%",
        ]
        self._run(cmd)

    def set_b3_offline(self) -> None:
        self._run(["docker", "pause", self.container])

    def restore_proxy(self) -> None:
        cmd = ["docker", "unpause", self.container]
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError:
            # Container not paused is an acceptable idempotent state.
            pass
        except FileNotFoundError as exc:
            raise RuntimeError(f"Docker command failed: {' '.join(cmd)}") from exc

    def inspect_qdisc(self) -> str:
        iface = self._interface()
        return self._run(["docker", "exec", self.container, "tc", "qdisc", "show", "dev", iface]).stdout.strip()
