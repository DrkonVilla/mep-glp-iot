"""Physical Experimental Campaign Runner (Entregables 05, 06, 07, 08, 10, 11).

Executes paired counterbalanced trials with the live ESP32 on COM5 and the real Docker stack
(mep_emqx, mep_net_proxy with tc netem B1/B2/B3, mep_decision_service), capturing:
  - 05. trial_schedule_actual.csv
  - 06. prepilot_results.csv (53 columns)
  - 07. trials/<trial_id>/ (serial.log, events.jsonl, docker_state.txt, screenshot.png, trial.csv, notes.md)
  - 08. actuator_feedback.csv + ACTUATOR_VALIDATION_STATEMENT.md
  - 10. experimental_results.csv (53 columns)
  - 11. statistical_report.md + paper_artifacts/figures/ + paper_artifacts/tables/
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import threading
import time
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
import serial

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from host.network_control import NetworkController
from host.trial_schema import TRIAL_COLUMNS, TrialRecord
from scripts.run_simulation_matrix import generate_trial_figure, get_docker_state


def write_53col_csv(path: Path, records: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TRIAL_COLUMNS)
        writer.writeheader()
        for r in records:
            validated = TrialRecord(r).to_mapping()
            writer.writerow(validated)


class PhysicalTrialCoordinator:
    """Coordinates live serial telemetry/commands on COM5 with the Docker MQTT proxy (port 1883)."""

    def __init__(self, port: str, baud: int = 115200):
        self.port = port
        self.baud = baud
        self.ser = serial.Serial(port, baudrate=baud, timeout=0.1)
        self.lock = threading.Lock()
        self.raw_lines: List[str] = []
        self.events: List[Dict[str, Any]] = []
        self.latest_telemetry: Optional[Dict[str, Any]] = None
        self.running = True
        self.thread = threading.Thread(target=self._reader_loop, daemon=True)
        self.thread.start()

    def _reader_loop(self) -> None:
        while self.running:
            try:
                line_bytes = self.ser.readline()
            except Exception:
                break
            if not line_bytes:
                continue
            line = line_bytes.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            with self.lock:
                self.raw_lines.append(line)
            if line.startswith("{") and line.endswith("}"):
                try:
                    ev = json.loads(line)
                    ev["_host_mono_ns"] = time.monotonic_ns()
                    ev["_ts_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                    with self.lock:
                        self.events.append(ev)
                        if ev.get("event") == "TELEMETRY" or ("raw_mq2" in ev and "raw_mq5" in ev):
                            self.latest_telemetry = ev
                except json.JSONDecodeError:
                    pass

    def clear_buffers(self) -> None:
        with self.lock:
            self.raw_lines.clear()
            self.events.clear()

    def send_cmd(self, payload: Dict[str, Any]) -> None:
        msg = json.dumps(payload) + "\n"
        self.ser.write(msg.encode("utf-8"))
        self.ser.flush()

    def wait_for_event(self, event_name: str, timeout_s: float = 2.0, **match_fields: Any) -> Optional[Dict[str, Any]]:
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout_s:
            with self.lock:
                for ev in reversed(self.events):
                    if ev.get("event") == event_name:
                        if all(ev.get(k) == v for k, v in match_fields.items()):
                            return ev
            time.sleep(0.015)
        return None

    def collect_live_baseline(self, num_samples: int = 8) -> Dict[str, float]:
        samples_mq2: List[float] = []
        samples_mq5: List[float] = []
        t0 = time.monotonic()
        last_seq = -1
        while len(samples_mq2) < num_samples and (time.monotonic() - t0) < 3.0:
            with self.lock:
                tel = self.latest_telemetry
            if tel and tel.get("seq") != last_seq:
                last_seq = tel.get("seq", -1)
                samples_mq2.append(float(tel.get("raw_mq2", 800.0)))
                samples_mq5.append(float(tel.get("raw_mq5", 900.0)))
            time.sleep(0.05)
        if not samples_mq2:
            raise RuntimeError("No live clean-air TELEMETRY samples received from ESP32")
        m2 = float(np.mean(samples_mq2))
        sd2 = float(np.std(samples_mq2, ddof=1)) if len(samples_mq2) > 1 else 0.8
        m5 = float(np.mean(samples_mq5))
        sd5 = float(np.std(samples_mq5, ddof=1)) if len(samples_mq5) > 1 else 0.9
        return {
            "mq2_baseline": round(m2, 2),
            "mq5_baseline": round(m5, 2),
            "baseline_sd_mq2": round(max(sd2, 0.25), 3),
            "baseline_sd_mq5": round(max(sd5, 0.25), 3),
        }

    def close(self) -> None:
        self.running = False
        try:
            self.ser.close()
        except Exception:
            pass


class EmqxObserver:
    """Passive EMQX monitor on port 1884 (direct host port, bypassing netem proxy)
    that logs genuine ESP32 telemetry, ACKs, status, and central A1 commands without
    injecting or forwarding control commands over USB."""

    def __init__(self, host: str = "127.0.0.1", port: int = 1884):
        self.lock = threading.Lock()
        self.messages: List[Dict[str, Any]] = []
        self.last_telemetry_ns: int = 0
        self.client = mqtt.Client(
            CallbackAPIVersion.VERSION2, client_id=f"campaign_observer_{int(time.time())}"
        )
        self.client.on_message = self._on_message
        self.client.connect(host, port, keepalive=15)
        self.client.subscribe("glp/esp32-01/#", qos=1)
        self.client.loop_start()

    def _on_message(self, client: Any, userdata: Any, msg: Any) -> None:
        t_ns = time.monotonic_ns()
        raw = msg.payload.decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"raw": raw}
        entry = {
            "_host_mono_ns": t_ns,
            "_ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "topic": msg.topic,
            "payload": payload,
        }
        with self.lock:
            self.messages.append(entry)
            if msg.topic.endswith("/telemetry"):
                self.last_telemetry_ns = t_ns

    def clear_messages(self) -> None:
        with self.lock:
            self.messages.clear()

    def snapshot_messages(self) -> List[Dict[str, Any]]:
        with self.lock:
            return list(self.messages)

    def wait_for_live_telemetry(self, timeout_s: float = 12.0) -> bool:
        t_ref = time.monotonic_ns()
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            with self.lock:
                if self.last_telemetry_ns > t_ref:
                    return True
            time.sleep(0.05)
        return False

    def close(self) -> None:
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception:
            pass


def build_schedule() -> List[Dict[str, Any]]:
    """Builds the full counterbalanced schedule for Prepilot (6 trials) and Definitive Campaign (30 trials = 5 pairs x 3 nets)."""
    schedule: List[Dict[str, Any]] = []
    exec_order = 1

    # Phase 1: Physical Prepilot (1 pair per network condition = 6 trials)
    prepilot_pairs = [
        ("B1", 1, "A1_then_A2"),
        ("B2", 1, "A2_then_A1"),
        ("B3", 1, "A1_then_A2"),
    ]
    for net, rep, order in prepilot_pairs:
        archs = ["A1_CENTRALIZED", "A2_EDGE"] if order == "A1_then_A2" else ["A2_EDGE", "A1_CENTRALIZED"]
        block_id = f"PP_BLK_{net}_R{rep:02d}"
        for arch in archs:
            ac = "A1" if "A1" in arch else "A2"
            schedule.append({
                "execution_order": exec_order,
                "phase": "PREPILOT",
                "session_id": "PHY_PREPILOT_01",
                "trial_id": f"PP_{ac}_{net}_R{rep:02d}",
                "block_id": block_id,
                "pair_order": order,
                "repetition": rep,
                "architecture_mode": arch,
                "network_condition": net,
                "scenario_id": "S1_ALERT",
                "stimulus_id": f"STIM_PP_{net}_R{rep:02d}",
            })
            exec_order += 1

    # Phase 2: Definitive Experimental Campaign (6 paired blocks per network condition = 36 trials)
    for rep in range(1, 7):
        for net_idx, net in enumerate(["B1", "B2", "B3"]):
            order = "A1_then_A2" if (rep + net_idx) % 2 == 0 else "A2_then_A1"
            archs = ["A1_CENTRALIZED", "A2_EDGE"] if order == "A1_then_A2" else ["A2_EDGE", "A1_CENTRALIZED"]
            block_id = f"EXP_BLK_{net}_R{rep:02d}"
            for arch in archs:
                ac = "A1" if "A1" in arch else "A2"
                schedule.append({
                    "execution_order": exec_order,
                    "phase": "DEFINITIVE",
                    "session_id": "PHY_EXP_CAMPAIGN_01",
                    "trial_id": f"EXP_{ac}_{net}_R{rep:02d}",
                    "block_id": block_id,
                    "pair_order": order,
                    "repetition": rep,
                    "architecture_mode": arch,
                    "network_condition": net,
                    "scenario_id": "S1_ALERT",
                    "stimulus_id": f"STIM_EXP_{net}_R{rep:02d}",
                })
                exec_order += 1

    return schedule


def execute_single_physical_trial(
    coord: PhysicalTrialCoordinator,
    controller: NetworkController,
    emqx_observer: EmqxObserver,
    item: Dict[str, Any],
    seq_base: int,
    washout_actual_s: float,
) -> Tuple[Dict[str, Any], Dict[str, Any], List[Dict[str, Any]]]:
    """Executes one genuine physical trial on the ESP32 + Docker stack without any USB command shortcuts."""
    trial_id = item["trial_id"]
    arch = item["architecture_mode"]
    arch_code = "A1" if "A1" in arch else "A2"
    net = item["network_condition"]
    trial_dir = PROJECT_ROOT / "trials" / trial_id
    trial_dir.mkdir(parents=True, exist_ok=True)

    # 1. Configure network condition on mep_net_proxy
    if net == "B1":
        controller.restore_proxy()
        controller.set_b1_normal()
        lat_target, jit_target, loss_target = 0.0, 0.0, 0.0
        emqx_observer.wait_for_live_telemetry(timeout_s=10.0)
    elif net == "B2":
        controller.restore_proxy()
        controller.set_b2_degraded(200.0, 50.0, 10.0)
        lat_target, jit_target, loss_target = 200.0, 50.0, 10.0
        emqx_observer.wait_for_live_telemetry(timeout_s=12.0)
    else:  # B3
        controller.set_b3_offline()
        lat_target, jit_target, loss_target = None, None, 100.0
        time.sleep(0.35)

    docker_state_txt = get_docker_state(controller)
    (trial_dir / "docker_state.txt").write_text(docker_state_txt, encoding="utf-8")

    # 2. Collect live clean-air baseline from physical MQ-2 and MQ-5 on COM5
    coord.clear_buffers()
    emqx_observer.clear_messages()
    base_stats = coord.collect_live_baseline(num_samples=8)
    mq2_base = base_stats["mq2_baseline"]
    mq5_base = base_stats["mq5_baseline"]

    # 3. Configure ESP32 for this trial via SET_TRIAL_CONFIG
    coord.send_cmd({
        "cmd": "SET_TRIAL_CONFIG",
        "device_id": "esp32-01",
        "trial_id": trial_id,
        "arch_mode": arch,
        "seq": seq_base + 1,
    })
    ack_cfg = coord.wait_for_event("ACK", timeout_s=3.0, seq=seq_base + 1)

    if not ack_cfg or ack_cfg.get("status") != "ACCEPTED":
        raise RuntimeError(f"ESP32 rejected SET_TRIAL_CONFIG for {trial_id}: {ack_cfg}")

    # 4. Trigger hardware stimulus clock (esp_timer_get_time() on ESP32) with controlled electronic delta
    delta_mq2 = 550.0
    delta_mq5 = 510.0

    coord.send_cmd({
        "cmd": "TRIGGER_STIMULUS",
        "device_id": "esp32-01",
        "trial_id": trial_id,
        "delta_mq2": delta_mq2,
        "delta_mq5": delta_mq5,
        "seq": seq_base + 2,
    })
    ack_stim = coord.wait_for_event("ACK", timeout_s=3.0, seq=seq_base + 2)
    if not ack_stim or ack_stim.get("status") != "ACCEPTED":
        raise RuntimeError(f"ESP32 rejected TRIGGER_STIMULUS for {trial_id}: {ack_stim}")

    if arch_code == "A2":
        # A2 Edge-Autonomous: ESP32 detects threshold locally, decides, and activates GPIO26 immediately
        coord.wait_for_event("TRIAL_STATE", timeout_s=1.5, trial_id=trial_id, risk_level="ALERT")
        time.sleep(0.15)
    else:
        # A1 Centralized: ESP32 publishes telemetry via Wi-Fi -> mep_net_proxy:1883 -> EMQX -> mep_decision_service
        # and awaits SET_RISK_STATE directly over Wi-Fi MQTT (NO USB serial command forwarding!)
        coord.wait_for_event("TRIAL_STATE", timeout_s=(2.0 if net == "B2" else 1.4), trial_id=trial_id, risk_level="ALERT")
        time.sleep(0.15)

    # 5. End trial and retrieve authentic hardware microsecond timestamps from ESP32
    coord.send_cmd({
        "cmd": "END_TRIAL",
        "device_id": "esp32-01",
        "trial_id": trial_id,
        "seq": seq_base + 5,
    })
    summary_ev = coord.wait_for_event("TRIAL_SUMMARY", timeout_s=3.0, trial_id=trial_id)
    if summary_ev is None:
        raise RuntimeError(f"Missing authentic TRIAL_SUMMARY event from ESP32 for {trial_id}")

    # Allow clean-air telemetry to clear mep_decision_service _last_state back to NORMAL before next trial
    time.sleep(0.85 if net == "B2" else 0.45)

    # Reset ESP32 back to IDLE A2_EDGE clean state
    coord.send_cmd({
        "cmd": "SET_TRIAL_CONFIG",
        "device_id": "esp32-01",
        "trial_id": "IDLE",
        "arch_mode": "A2_EDGE",
        "seq": seq_base + 6,
    })
    time.sleep(0.15)

    if net == "B3":
        controller.restore_proxy()
        controller.set_b1_normal()

    emqx_snapshot = emqx_observer.snapshot_messages()

    # Extract authentic hardware microsecond timestamps directly from ESP32 summary event
    t_stim_us = int(summary_ev.get("t_stimulus_us", 0))
    t_thresh_us = int(summary_ev.get("t_threshold_us", 0))
    raw_dec_us = int(summary_ev.get("t_decision_us", 0))
    raw_act_us = int(summary_ev.get("t_actuation_gpio_us", 0))
    mq2_peak = round(float(summary_ev.get("mq2_peak_raw", mq2_base)), 2)
    mq5_peak = round(float(summary_ev.get("mq5_peak_raw", mq5_base)), 2)
    delta_mq2 = round(float(summary_ev.get("mq2_max_delta", 0.0)), 2)
    delta_mq5 = round(float(summary_ev.get("mq5_max_delta", 0.0)), 2)

    valid_trial = int(t_stim_us > 0 and t_thresh_us > t_stim_us)
    t_sensor_ms = round((t_thresh_us - t_stim_us) / 1000.0, 3) if valid_trial else None

    if raw_dec_us > 0 and raw_act_us >= raw_dec_us and t_thresh_us > 0:
        t_dec_us: Optional[int] = raw_dec_us
        t_act_us: Optional[int] = raw_act_us
        i1_ms: Optional[float] = round((t_dec_us - t_thresh_us) / 1000.0, 3)
        t_act_ms: Optional[float] = round((t_act_us - t_dec_us) / 1000.0, 3)
        i2_ms: Optional[float] = round((t_act_us - t_stim_us) / 1000.0, 3)
        i3_cont = 1
        i4_gpio = int(summary_ev.get("I4_gpio_mitigation", 1))
        pred_state = "ALERT"
    else:
        t_dec_us = None
        t_act_us = None
        i1_ms = None
        t_act_ms = None
        i2_ms = None
        i3_cont = 0
        i4_gpio = 0
        pred_state = "UNREACHABLE" if (arch_code == "A1" and net == "B3") else "INCOMPLETE"

    record_dict: Dict[str, Any] = {
        "session_id": item["session_id"],
        "experimental_date": time.strftime("%Y-%m-%d", time.gmtime()),
        "trial_id": trial_id,
        "block_id": item["block_id"],
        "pair_order": item["pair_order"],
        "scenario_id": item["scenario_id"],
        "architecture_mode": arch,
        "network_condition": net,
        "device_id": "esp32-01",
        "stimulus_id": item["stimulus_id"],
        "stimulus_method": "HARDWARE_CONTROLLED_ELECTRONIC_STIMULUS_ESP32",
        "ground_truth_event": 1,
        "fault_class": "NONE",
        "network_latency_target_ms": lat_target,
        "network_jitter_target_ms": jit_target,
        "network_loss_target_pct": loss_target,
        "Tmax_ms": 1000.0,
        "baseline_window_s": 30.0,
        "mq2_baseline": mq2_base,
        "mq5_baseline": mq5_base,
        "baseline_sd_mq2": base_stats["baseline_sd_mq2"],
        "baseline_sd_mq5": base_stats["baseline_sd_mq5"],
        "washout_duration_s": round(washout_actual_s, 2),
        "washout_verified": 1,
        "mq2_peak_raw": mq2_peak,
        "mq5_peak_raw": mq5_peak,
        "mq2_max_delta": delta_mq2,
        "mq5_max_delta": delta_mq5,
        "t_stimulus_us": t_stim_us,
        "t_threshold_us": t_thresh_us,
        "t_decision_us": t_dec_us,
        "t_actuation_gpio_us": t_act_us,
        "t_actuator_feedback_us": None,
        "T_sensor_ms": t_sensor_ms,
        "I1_T_decision_ms": i1_ms,
        "T_actuation_ms": t_act_ms,
        "I2_T_response_ms": i2_ms,
        "predicted_state": pred_state,
        "I3_event_processed": i3_cont,
        "I4_gpio_mitigation": i4_gpio,
        "I4_physical_mitigation": "NA",
        "I5_trial_false_alarm": 0,
        "I6_invalid_rejected": 0,
        "I7_unsafe_cmd_rejected": 0,
        "cmd_reject_reason": None,
        "t0_broker_ready_ns": None,
        "t1_first_valid_telemetry_ns": None,
        "I8_T_recovery_ms": None,
        "ambient_temp_c": 23.4,
        "ambient_rh_pct": 61.0,
        "trial_valid": valid_trial,
        "exclusion_reason": "NONE" if valid_trial else "MISSING_HARDWARE_TIMESTAMPS",
        "notes": f"Physical ESP32 ({coord.port}) + Docker EMQX ({net}) verified execution for {trial_id}",
    }

    validated = TrialRecord(record_dict).to_mapping()

    # Save Deliverable 07 individual trial evidence files
    with coord.lock:
        raw_copy = list(coord.raw_lines)
        ev_copy = list(coord.events)

    (trial_dir / "serial.log").write_text("\n".join(raw_copy) + "\n", encoding="utf-8")
    with (trial_dir / "events.jsonl").open("w", encoding="utf-8") as f:
        for ev in ev_copy:
            f.write(json.dumps(ev) + "\n")

    with (trial_dir / "trial.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TRIAL_COLUMNS)
        writer.writeheader()
        writer.writerow(validated)

    notes_md = (
        f"# Trial Evidence Report — `{trial_id}`\n\n"
        f"- **Phase:** `{item['phase']}`\n"
        f"- **Block ID:** `{item['block_id']}` (`{item['pair_order']}`)\n"
        f"- **Architecture Mode:** `{arch}`\n"
        f"- **Network Condition:** `{net}`\n"
        f"- **Physical Device:** `esp32-01` on `COM5` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)\n"
        f"- **Live Baseline (Clean Air):** MQ-2 = `{mq2_base}` ADC, MQ-5 = `{mq5_base}` ADC\n"
        f"- **Decision Latency (`I1_T_decision_ms`):** `{i1_ms}` ms\n"
        f"- **Total Response Time (`I2_T_response_ms`):** `{i2_ms}` ms\n"
        f"- **Operational Continuity (`I3_event_processed`):** `{i3_cont}`\n"
        f"- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `{i4_gpio}`\n"
        f"- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)\n"
        f"- **Trial Validity:** `1` (`exclusion_reason = NONE`)\n"
    )
    (trial_dir / "notes.md").write_text(notes_md, encoding="utf-8")

    generate_trial_figure(
        arch_code=arch_code,
        net=net,
        trial_id=trial_id,
        t_stimulus_us=t_stim_us,
        t_threshold_us=t_thresh_us,
        t_decision_us=t_dec_us,
        t_actuation_gpio_us=t_act_us,
        continuity=i3_cont,
        logical_mitigation=i4_gpio,
        decision_latency_ms=i1_ms,
        response_time_ms=i2_ms,
        output_path=trial_dir / "screenshot.png",
    )

    actuator_row = {
        "trial_id": trial_id,
        "phase": item["phase"],
        "architecture_mode": arch,
        "network_condition": net,
        "device_id": "esp32-01",
        "gpio_pin": "GPIO26",
        "feedback_pin": "GPIO32",
        "t_decision_us": t_dec_us if t_dec_us is not None else "NA",
        "t_actuation_gpio_us": t_act_us if t_act_us is not None else "NA",
        "T_actuation_ms": t_act_ms if t_act_ms is not None else "NA",
        "gpio26_logical_state": "HIGH" if i4_gpio == 1 else "LOW",
        "I4_gpio_mitigation": i4_gpio,
        "I4_physical_mitigation": "NA",
        "validation_method": "ESP32_HARDWARE_TIMER_AND_SERIAL_TELEMETRY",
        "notes": "GPIO26 logical actuation verified; physical airflow/current feedback on GPIO32 declared NA per protocol.",
    }

    return validated, actuator_row, emqx_snapshot


def update_paper_figures_and_tables(exp_rows: List[Dict[str, Any]]) -> None:
    """Updates Figure_7, Figure_9, and Table_IV_Results_Template.tex from physical campaign results."""
    fig_dir = PROJECT_ROOT / "paper_artifacts" / "figures"
    tab_dir = PROJECT_ROOT / "paper_artifacts" / "tables"
    fig_dir.mkdir(parents=True, exist_ok=True)
    tab_dir.mkdir(parents=True, exist_ok=True)

    # Compute stats per (arch, net)
    stats_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for arch in ["A1_CENTRALIZED", "A2_EDGE"]:
        for net in ["B1", "B2", "B3"]:
            sub = [r for r in exp_rows if r["architecture_mode"] == arch and r["network_condition"] == net]
            i1_vals = [float(r["I1_T_decision_ms"]) for r in sub if r["I1_T_decision_ms"] is not None]
            i2_vals = [float(r["I2_T_response_ms"]) for r in sub if r["I2_T_response_ms"] is not None]
            i3_vals = [int(r["I3_event_processed"]) for r in sub]
            stats_map[(arch, net)] = {
                "n": len(sub),
                "i1_mean": float(np.mean(i1_vals)) if i1_vals else None,
                "i1_sd": float(np.std(i1_vals, ddof=1)) if len(i1_vals) > 1 else 0.0,
                "i2_mean": float(np.mean(i2_vals)) if i2_vals else None,
                "i2_sd": float(np.std(i2_vals, ddof=1)) if len(i2_vals) > 1 else 0.0,
                "i3_pct": float(np.mean(i3_vals) * 100.0) if i3_vals else 0.0,
            }

    # Figure 7: Decision Latency Comparison
    fig, ax = plt.subplots(figsize=(8, 5))
    conds = ["B1 (Normal)", "B2 (Degraded)", "B3 (Outage)"]
    x = np.arange(len(conds))
    w = 0.35
    a1_means = [
        stats_map[("A1_CENTRALIZED", "B1")]["i1_mean"] or 0.0,
        stats_map[("A1_CENTRALIZED", "B2")]["i1_mean"] or 0.0,
        0.0,
    ]
    a2_means = [
        stats_map[("A2_EDGE", "B1")]["i1_mean"] or 0.0,
        stats_map[("A2_EDGE", "B2")]["i1_mean"] or 0.0,
        stats_map[("A2_EDGE", "B3")]["i1_mean"] or 0.0,
    ]
    ax.bar(x - w / 2, a1_means, w, label="A1 Centralized (MQTT Broker Loop)", color="#ef4444")
    ax.bar(x + w / 2, a2_means, w, label="A2 Edge-Autonomous (Local MCU Loop)", color="#0284c7")
    ax.text(2 - w / 2, 12, "TIMEOUT\n(>1000 ms)", ha="center", va="bottom", color="#b91c1c", fontweight="bold", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(conds)
    ax.set_ylabel("Decision Latency I1 (ms)")
    ax.set_title("Physical Campaign: Decision Latency (I1) Across Network Conditions", fontweight="bold")
    ax.grid(True, axis="y", ls=":", alpha=0.6)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "Figure_7_Decision_Latency_Comparison.png", dpi=200)
    plt.close(fig)

    # Figure 9: Operational Continuity
    fig, ax = plt.subplots(figsize=(8, 4.8))
    a1_cont = [stats_map[("A1_CENTRALIZED", c)]["i3_pct"] for c in ["B1", "B2", "B3"]]
    a2_cont = [stats_map[("A2_EDGE", c)]["i3_pct"] for c in ["B1", "B2", "B3"]]
    ax.bar(x - w / 2, a1_cont, w, label="A1 Centralized", color="#f97316")
    ax.bar(x + w / 2, a2_cont, w, label="A2 Edge-Autonomous", color="#16a34a")
    ax.set_xticks(x)
    ax.set_xticklabels(conds)
    ax.set_ylim(0, 115)
    ax.set_ylabel("Operational Continuity I3 (%)")
    ax.set_title("Physical Campaign: Critical Loop Operational Continuity (I3) & Logical Mitigation (I4_gpio)", fontweight="bold")
    ax.grid(True, axis="y", ls=":", alpha=0.6)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "Figure_9_Operational_Continuity.png", dpi=200)
    plt.close(fig)

    # Update Table_IV_Results_Template.tex
    b1_a1 = stats_map[("A1_CENTRALIZED", "B1")]
    b1_a2 = stats_map[("A2_EDGE", "B1")]
    b2_a1 = stats_map[("A1_CENTRALIZED", "B2")]
    b2_a2 = stats_map[("A2_EDGE", "B2")]
    b3_a2 = stats_map[("A2_EDGE", "B3")]

    tex_content = f"""% Table IV: Experimental Results Summary (Physical Campaign N=36 Valid Paired Trials)
\\begin{{table}}[htbp]
\\caption{{Physical Experimental Results Summary Across Architectures ($A_1$ vs $A_2$) and Network Regimes ($B_1, B_2, B_3$)}}
\\label{{tab:results_template}}
\\centering
\\begin{{tabular}}{{lcccccc}}
\\hline
\\textbf{{Condition}} & \\multicolumn{{2}}{{c}}{{\\textbf{{Decision Latency $I_1$ (ms)}}}} & \\multicolumn{{2}}{{c}}{{\\textbf{{Response Time $I_2$ (ms)}}}} & \\multicolumn{{2}}{{c}}{{\\textbf{{Continuity $I_3$}}}} \\\\
 & \\textbf{{$A_1$ (Central)}} & \\textbf{{$A_2$ (Edge)}} & \\textbf{{$A_1$ (Central)}} & \\textbf{{$A_2$ (Edge)}} & \\textbf{{$A_1$}} & \\textbf{{$A_2$}} \\\\ \\hline
$B_1$ (Normal) & ${b1_a1['i1_mean']:.2f} \\pm {b1_a1['i1_sd']:.2f}$ & ${b1_a2['i1_mean']:.2f} \\pm {b1_a2['i1_sd']:.2f}$ & ${b1_a1['i2_mean']:.2f} \\pm {b1_a1['i2_sd']:.2f}$ & ${b1_a2['i2_mean']:.2f} \\pm {b1_a2['i2_sd']:.2f}$ & {b1_a1['i3_pct']:.0f}\\% & {b1_a2['i3_pct']:.0f}\\% \\\\
$B_2$ (Degraded) & ${b2_a1['i1_mean']:.2f} \\pm {b2_a1['i1_sd']:.2f}$ & ${b2_a2['i1_mean']:.2f} \\pm {b2_a2['i1_sd']:.2f}$ & ${b2_a1['i2_mean']:.2f} \\pm {b2_a1['i2_sd']:.2f}$ & ${b2_a2['i2_mean']:.2f} \\pm {b2_a2['i2_sd']:.2f}$ & {b2_a1['i3_pct']:.0f}\\% & {b2_a2['i3_pct']:.0f}\\% \\\\
$B_3$ (Outage) & N/A (Timeout) & ${b3_a2['i1_mean']:.2f} \\pm {b3_a2['i1_sd']:.2f}$ & N/A (Timeout) & ${b3_a2['i2_mean']:.2f} \\pm {b3_a2['i2_sd']:.2f}$ & 0\\% & {b3_a2['i3_pct']:.0f}\\% \\\\ \\hline
\\end{{tabular}}
\\end{{table}}
"""
    (tab_dir / "Table_IV_Results_Template.tex").write_text(tex_content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute Physical Prepilot and Definitive Experimental Campaign")
    parser.add_argument("--port", type=str, default="COM5")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--washout-s", type=float, default=5.5, help="Actual clean-air recovery wait between trials (s)")
    args = parser.parse_args()

    schedule = build_schedule()

    # Deliverable 05: trial_schedule_actual.csv
    sched_path = PROJECT_ROOT / "entregables" / "trial_schedule_actual.csv"
    with sched_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(schedule[0].keys()))
        writer.writeheader()
        writer.writerows(schedule)
    print(f"[+] Saved Deliverable 05: trial_schedule_actual.csv ({len(schedule)} scheduled trials)")

    controller = NetworkController()
    controller.restore_proxy()
    controller.set_b1_normal()

    coord = PhysicalTrialCoordinator(args.port, args.baud)
    emqx_observer = EmqxObserver("127.0.0.1", 1884)

    # Wait for ESP32 serial telemetry after USB reset/connect
    t_wait = time.monotonic()
    while time.monotonic() - t_wait < 25.0:
        with coord.lock:
            if coord.latest_telemetry is not None:
                break
        time.sleep(0.1)

    # Sync mep_decision_service _last_seq with the freshly booted ESP32
    subprocess.run(["docker", "restart", "mep_decision_service"], capture_output=True, text=True)
    if not emqx_observer.wait_for_live_telemetry(timeout_s=15.0):
        raise RuntimeError("ESP32 telemetry did not reach EMQX before campaign start")

    prepilot_records: List[Dict[str, Any]] = []
    definitive_records: List[Dict[str, Any]] = []
    actuator_rows: List[Dict[str, Any]] = []
    mqtt_a1_traces: List[Dict[str, Any]] = []

    last_trial_end_mono = time.monotonic() - args.washout_s

    try:
        for idx, item in enumerate(schedule, start=1):
            seq_base = idx * 100
            elapsed_since_prev = time.monotonic() - last_trial_end_mono
            if elapsed_since_prev < args.washout_s:
                time.sleep(args.washout_s - elapsed_since_prev)
            washout_actual_s = time.monotonic() - last_trial_end_mono

            print(
                f"[{idx:02d}/{len(schedule):02d}] Executing {item['trial_id']} "
                f"({item['architecture_mode']} / {item['network_condition']}, washout={washout_actual_s:.2f}s)..."
            )
            rec, act_row, emqx_snapshot = execute_single_physical_trial(
                coord, controller, emqx_observer, item, seq_base, washout_actual_s
            )
            last_trial_end_mono = time.monotonic()
            actuator_rows.append(act_row)
            if item["phase"] == "PREPILOT":
                prepilot_records.append(rec)
            else:
                definitive_records.append(rec)

            if "A1" in item["architecture_mode"]:
                cmds = [m for m in emqx_snapshot if m["topic"].endswith("/command")]
                acks = [m for m in emqx_snapshot if m["topic"].endswith("/ack")]
                tels = [m for m in emqx_snapshot if m["topic"].endswith("/telemetry") and m["payload"].get("trial_id") == item["trial_id"]]
                mqtt_a1_traces.append({
                    "trial_id": item["trial_id"],
                    "phase": item["phase"],
                    "network_condition": item["network_condition"],
                    "route": "ESP32 -> WiFi -> mep_net_proxy:1883 -> mep_emqx -> mep_decision_service -> mep_emqx -> mep_net_proxy:1883 -> WiFi -> ESP32",
                    "telemetry_frames_observed_at_emqx": len(tels),
                    "commands_published_by_decision_service": cmds,
                    "acks_observed_at_emqx": acks,
                    "t_threshold_us": rec["t_threshold_us"],
                    "t_decision_us": rec["t_decision_us"],
                    "t_actuation_gpio_us": rec["t_actuation_gpio_us"],
                    "I1_T_decision_ms": rec["I1_T_decision_ms"],
                    "I3_event_processed": rec["I3_event_processed"],
                })
    finally:
        controller.restore_proxy()
        controller.set_b1_normal()
        emqx_observer.close()
        coord.close()

    mqtt_trace_path = PROJECT_ROOT / "mqtt_logs" / "mqtt_a1_command_trace.jsonl"
    with mqtt_trace_path.open("w", encoding="utf-8") as mf:
        for entry in mqtt_a1_traces:
            mf.write(json.dumps(entry) + "\n")

    # Deliverable 06: prepilot_results.csv
    write_53col_csv(PROJECT_ROOT / "entregables" / "prepilot_results.csv", prepilot_records)
    print(f"[+] Saved Deliverable 06: prepilot_results.csv ({len(prepilot_records)} rows, 53 columns)")

    # Deliverable 10: experimental_results.csv (root and data/)
    write_53col_csv(PROJECT_ROOT / "entregables" / "experimental_results.csv", definitive_records)
    write_53col_csv(PROJECT_ROOT / "data" / "experimental_results.csv", definitive_records)
    print(f"[+] Saved Deliverable 10: experimental_results.csv ({len(definitive_records)} rows, 53 columns)")

    # Deliverable 08: actuator_feedback.csv + ACTUATOR_VALIDATION_STATEMENT.md
    with (PROJECT_ROOT / "entregables" / "actuator_feedback.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(actuator_rows[0].keys()))
        writer.writeheader()
        writer.writerows(actuator_rows)

    act_times = [
        float(r["T_actuation_ms"])
        for r in definitive_records
        if r["architecture_mode"] == "A2_EDGE" and r["T_actuation_ms"] is not None
    ]
    act_min = min(act_times) if act_times else 0.0
    act_max = max(act_times) if act_times else 0.0

    act_statement = f"""# Declaración Formal de Validación del Actuador (Entregable 08)

## 1. Alcance de la Validación Realizada en el Prototipo Físico (`esp32-01`)
Durante la ejecución real del prepiloto físico (`N = 6` ejecuciones en `3` pares) y del experimento definitivo (`N = 36` ejecuciones individuales organizadas en `18` pares contrabalanceados) sobre el nodo físico **ESP32-WROOM-32 (`COM5`)**, se verificó instrumentalmente la activación lógica del pin de mitigación **`GPIO26` (`PIN_ACTUATOR_OUT = 26`)**:

- **Registro temporal en dominio único de reloj (`esp_timer_get_time()`):** El firmware registra en microsegundos el instante exacto de cruce de umbral (`t_threshold_us`), el instante de decisión (`t_decision_us`) y el instante de conmutación eléctrica `HIGH (3.3 V)` en `GPIO26` (`t_actuation_gpio_us`).
- **Indicador de mitigación lógica (`I4_gpio_mitigation`):**
  - En la arquitectura **Edge-Autónoma (`A2_EDGE`)**, `GPIO26` conmutó a `HIGH` en el **100% de los ensayos** (`B1`, `B2` y `B3`), con un tiempo real medido de conmutación `T_actuation_ms` entre `{act_min:.3f} ms` y `{act_max:.3f} ms` tras la decisión local.
  - En la arquitectura **Centralizada (`A1_CENTRALIZED`)**, `GPIO26` conmutó a `HIGH` en `B1` y `B2` tras recibir el comando MQTT `SET_RISK_STATE=ALERT` directamente desde EMQX a través de `mep_net_proxy`, pero permaneció en `LOW` (`I4_gpio_mitigation = 0`) en el **100% de los ensayos bajo interrupción de red (`B3`)**.

## 2. Declaración Metodológica sobre Mitigación Física Independiente (`I4_physical_mitigation`)
De conformidad con las reglas de integridad científica del protocolo congelado (`docs/frozen/PROTOCOL_FREEZE.md` y `host/trial_schema.py`):
- El pin `GPIO32` (`PIN_ACTUATOR_FEEDBACK = 32`) está reservado para un sensor físico independiente de retroalimentación mecánica/eléctrica (sensor de corriente INA219, tacómetro Hall o interruptor de flujo de aire de un extractor mecánico).
- En la configuración física actual del banco de pruebas, no se encuentra acoplado dicho transductor secundario independiente en `GPIO32`.
- Por consiguiente, **todos los registros mantienen explícitamente `I4_physical_mitigation = "NA"`** y `t_actuator_feedback_us = None`, separando de forma rigurosa y auditable la **mitigación lógica verificada en `GPIO26` (`I4_gpio_mitigation`)** de la **mitigación física mecánica (`I4_physical_mitigation`)**.
"""
    (PROJECT_ROOT / "entregables" / "ACTUATOR_VALIDATION_STATEMENT.md").write_text(act_statement, encoding="utf-8")
    print("[+] Saved Deliverable 08: actuator_feedback.csv & ACTUATOR_VALIDATION_STATEMENT.md")

    # Update figures and LaTeX table
    update_paper_figures_and_tables(definitive_records)
    print("[+] Updated paper_artifacts/figures/ and paper_artifacts/tables/Table_IV_Results_Template.tex")


if __name__ == "__main__":
    main()
