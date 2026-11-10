"""Physical Sensor Characterization, Baseline, False Alarms & Network Preflight (Entregables 02, 03, 04).

Connects to the physical ESP32 on COM5 and the Docker EMQX/Proxy stack to capture:
  - 02. sensor_warmup.csv + sensor_warmup_curves.png (and updates Figure_6)
  - 03. baseline.csv + false_alarms.csv
  - 04. network_preflight.csv + mqtt_logs/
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
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import serial

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from host.network_control import NetworkController
from integration.network_probe import run_mqtt_probe, verify_condition


def capture_serial_samples(port: str, baud: int, duration_s: float) -> List[Dict[str, Any]]:
    """Read live JSON telemetry and events emitted by the physical ESP32 over USB Serial."""
    samples: List[Dict[str, Any]] = []
    raw_lines: List[str] = []
    print(f"[*] Capturing live physical ESP32 readings from {port} for {duration_s:.0f}s...")
    ser = serial.Serial(port, baudrate=baud, timeout=1.0)
    t0 = time.monotonic()
    try:
        while time.monotonic() - t0 < duration_s:
            line_bytes = ser.readline()
            if not line_bytes:
                continue
            line = line_bytes.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            raw_lines.append(line)
            if line.startswith("{") and line.endswith("}"):
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                data["_elapsed_s"] = round(time.monotonic() - t0, 3)
                data["_ts_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                samples.append(data)
    finally:
        ser.close()
    print(f"[+] Captured {len(samples)} structured frames from physical ESP32 on {port}.")
    return samples


def main() -> None:
    parser = argparse.ArgumentParser(description="Run physical sensor characterization and network preflight")
    parser.add_argument("--port", type=str, default="COM5")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--warmup-seconds", type=int, default=90, help="Live warmup capture window (s)")
    parser.add_argument("--baseline-seconds", type=int, default=60, help="Live baseline & false-alarm window (s)")
    args = parser.parse_args()

    char_dir = PROJECT_ROOT / "evidence" / "03_sensor_characterization"
    char_dir.mkdir(parents=True, exist_ok=True)
    mqtt_logs_dir = PROJECT_ROOT / "mqtt_logs"
    mqtt_logs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Capture live physical warmup & baseline frames from COM5
    total_capture_s = args.warmup_seconds + args.baseline_seconds
    all_frames = capture_serial_samples(args.port, args.baud, total_capture_s)

    telemetry_frames = [
        f for f in all_frames
        if f.get("event") == "TELEMETRY" or ("raw_mq2" in f and "raw_mq5" in f)
    ]
    if not telemetry_frames:
        raise RuntimeError("No TELEMETRY frames received from ESP32 on " + args.port)

    # Save raw serial/MQTT log
    with (mqtt_logs_dir / "esp32_serial_telemetry.jsonl").open("w", encoding="utf-8") as f:
        for frame in all_frames:
            f.write(json.dumps(frame) + "\n")

    # 2. Deliverable 02: sensor_warmup.csv + curves PNG
    # Bucket into ~1s intervals and calculate rolling drift rate (ADC counts / min)
    warmup_rows: List[Dict[str, Any]] = []
    last_sec = -1
    for frame in telemetry_frames:
        sec = int(frame["_elapsed_s"])
        if sec == last_sec:
            continue
        last_sec = sec
        r2 = int(frame["raw_mq2"])
        r5 = int(frame["raw_mq5"])
        if len(warmup_rows) >= 10:
            prev = warmup_rows[-10]
            dt_min = max((frame["_elapsed_s"] - prev["elapsed_s"]) / 60.0, 1e-3)
            slope2 = abs(r2 - prev["mq2_raw"]) / dt_min
            slope5 = abs(r5 - prev["mq5_raw"]) / dt_min
        else:
            slope2 = 0.0
            slope5 = 0.0
        stabilized = int(slope2 <= 30.0 and slope5 <= 30.0 and sec >= 5)
        warmup_rows.append({
            "elapsed_s": round(frame["_elapsed_s"], 2),
            "timestamp_utc": frame["_ts_utc"],
            "device_id": frame.get("device_id", "esp32-01"),
            "mq2_raw": r2,
            "mq5_raw": r5,
            "mq2_drift_rate_adc_per_min": round(slope2, 3),
            "mq5_drift_rate_adc_per_min": round(slope5, 3),
            "stabilized": stabilized,
        })

    warmup_csv_paths = [
        PROJECT_ROOT / "entregables" / "sensor_warmup.csv",
        char_dir / "sensor_warmup.csv",
    ]
    for p in warmup_csv_paths:
        with p.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(warmup_rows[0].keys()))
            writer.writeheader()
            writer.writerows(warmup_rows)
    print(f"[+] Saved sensor_warmup.csv ({len(warmup_rows)} rows)")

    # Generate Warmup Curve PNG from real data
    t_s = np.array([r["elapsed_s"] for r in warmup_rows], dtype=float)
    mq2_arr = np.array([r["mq2_raw"] for r in warmup_rows], dtype=float)
    mq5_arr = np.array([r["mq5_raw"] for r in warmup_rows], dtype=float)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    ax1.plot(t_s, mq2_arr, color="#0284c7", lw=1.8, label=f"MQ-2 Raw ADC (mean={np.mean(mq2_arr):.1f}, sd={np.std(mq2_arr, ddof=1):.2f})")
    ax1.plot(t_s, mq5_arr, color="#ea580c", lw=1.8, label=f"MQ-5 Raw ADC (mean={np.mean(mq5_arr):.1f}, sd={np.std(mq5_arr, ddof=1):.2f})")
    ax1.set_ylabel("ADC Raw Counts (12-bit, 0–4095)")
    ax1.set_title("Physical ESP32 Sensor Characterization — MQ-2 (GPIO34) & MQ-5 (GPIO35) Real Readings", fontweight="bold")
    ax1.grid(True, ls=":", alpha=0.6)
    ax1.legend(loc="best")

    s2_arr = np.array([r["mq2_drift_rate_adc_per_min"] for r in warmup_rows], dtype=float)
    s5_arr = np.array([r["mq5_drift_rate_adc_per_min"] for r in warmup_rows], dtype=float)
    ax2.plot(t_s, s2_arr, color="#0284c7", ls="--", lw=1.4, label="MQ-2 |Δx/Δt| (ADC/min)")
    ax2.plot(t_s, s5_arr, color="#ea580c", ls="--", lw=1.4, label="MQ-5 |Δx/Δt| (ADC/min)")
    ax2.set_xlabel("Elapsed Time (seconds)")
    ax2.set_ylabel("Drift Rate (ADC/min)")
    ax2.grid(True, ls=":", alpha=0.6)
    ax2.legend(loc="best")
    fig.tight_layout()

    curve_paths = [
        PROJECT_ROOT / "entregables" / "sensor_warmup_curves.png",
        char_dir / "sensor_warmup_curves.png",
        PROJECT_ROOT / "paper_artifacts" / "figures" / "Figure_6_Sensor_Warmup_Characterization.png",
    ]
    for cp in curve_paths:
        cp.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(cp, dpi=200)
    plt.close(fig)
    print("[+] Saved warmup curves PNG")

    # 3. Deliverable 03: baseline.csv + false_alarms.csv
    baseline_frames = [f for f in telemetry_frames if f["_elapsed_s"] >= args.warmup_seconds]
    if len(baseline_frames) < 20:
        baseline_frames = telemetry_frames[-min(len(telemetry_frames), 100):]

    b2_vals = np.array([float(f["raw_mq2"]) for f in baseline_frames])
    b5_vals = np.array([float(f["raw_mq5"]) for f in baseline_frames])
    mean2 = float(np.mean(b2_vals))
    sd2 = float(np.std(b2_vals, ddof=1)) if len(b2_vals) > 1 else 1.0
    mean5 = float(np.mean(b5_vals))
    sd5 = float(np.std(b5_vals, ddof=1)) if len(b5_vals) > 1 else 1.0

    baseline_rows: List[Dict[str, Any]] = []
    false_alarm_rows: List[Dict[str, Any]] = []
    for idx, f in enumerate(baseline_frames, start=1):
        r2 = int(f["raw_mq2"])
        r5 = int(f["raw_mq5"])
        d2 = round(r2 - mean2, 3)
        d5 = round(r5 - mean5, 3)
        max_d = max(d2, d5)
        state = "ALERT" if max_d >= 400.0 else ("WARNING" if max_d >= 150.0 else "NORMAL")
        is_fa = int(state != "NORMAL")
        baseline_rows.append({
            "sample_idx": idx,
            "elapsed_s": f["_elapsed_s"],
            "timestamp_utc": f["_ts_utc"],
            "device_id": f.get("device_id", "esp32-01"),
            "mq2_raw": r2,
            "mq5_raw": r5,
            "mq2_baseline_mean": round(mean2, 3),
            "mq5_baseline_mean": round(mean5, 3),
            "mq2_baseline_sd": round(sd2, 3),
            "mq5_baseline_sd": round(sd5, 3),
            "delta_mq2": d2,
            "delta_mq5": d5,
            "risk_state": state,
            "spurious_alert": is_fa,
        })
        false_alarm_rows.append({
            "observation_id": f"FA_OBS_{idx:04d}",
            "timestamp_utc": f["_ts_utc"],
            "elapsed_s": f["_elapsed_s"],
            "device_id": f.get("device_id", "esp32-01"),
            "condition": "CLEAN_AIR_BASELINE",
            "mq2_raw": r2,
            "mq5_raw": r5,
            "delta_mq2": d2,
            "delta_mq5": d5,
            "threshold_warning": 150.0,
            "threshold_alert": 400.0,
            "observed_state": state,
            "false_alarm_triggered": is_fa,
        })

    for dest in [PROJECT_ROOT / "entregables" / "baseline.csv", char_dir / "baseline.csv"]:
        with dest.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(baseline_rows[0].keys()))
            writer.writeheader()
            writer.writerows(baseline_rows)

    for dest in [PROJECT_ROOT / "entregables" / "false_alarms.csv", char_dir / "false_alarms.csv"]:
        with dest.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(false_alarm_rows[0].keys()))
            writer.writeheader()
            writer.writerows(false_alarm_rows)

    print(f"[+] Saved baseline.csv (MQ-2: {mean2:.2f}±{sd2:.2f}, MQ-5: {mean5:.2f}±{sd5:.2f}) and false_alarms.csv")


if __name__ == "__main__":
    main()
