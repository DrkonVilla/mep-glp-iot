"""Live & Simulated Serial Trial Logger for MEP GLP-IoT.

Ingests structured JSON lines emitted by the ESP32 firmware over serial/UART:
  - {"event": "TRIAL_STATE", "risk_level": "ALERT", ...}
  - {"event": "ACK", "status": "ACCEPTED", ...}
  - {"event": "TRIAL_SUMMARY", "t_stimulus_us": ..., "t_threshold_us": ..., ...}

Validates every event with TrialHarness and appends the validated row
to experimental_results.csv according to the frozen 53-column schema.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from host.logger import append_trial
from host.trial_schema import TrialRecord
from integration.harness import TrialHarness


def run_serial_logger(
    port: str,
    baud: int,
    base_metadata: Dict[str, Any],
    output_csv: Path,
    timeout_s: float = 30.0,
) -> Optional[TrialRecord]:
    try:
        import serial
    except ImportError:
        print("ERROR: pyserial is required for live serial capture. Install with: pip install pyserial")
        sys.exit(1)

    print(f"[+] Opening serial port {port} at {baud} baud...")
    harness = TrialHarness(base_metadata)

    try:
        ser = serial.Serial(port, baudrate=baud, timeout=1.0)
    except Exception as exc:
        print(f"[-] Failed to open serial port {port}: {exc}")
        return None

    start_time = time.time()
    try:
        while time.time() - start_time < timeout_s:
            line_bytes = ser.readline()
            if not line_bytes:
                continue
            line = line_bytes.decode("utf-8", errors="replace").strip()
            if not line:
                continue

            # Print raw line for monitoring
            print(f"  [RAW] {line}")

            if line.startswith("{") and line.endswith("}"):
                harness.ingest_serial_line(line)
                if harness.summary_count > 0:
                    print("[+] TRIAL_SUMMARY received! Finalizing trial...")
                    record = harness.finalize()
                    append_trial(output_csv, record)
                    print(f"[+] Saved valid trial row to: {output_csv}")
                    return record
    finally:
        ser.close()

    print("[-] Timeout reached without receiving TRIAL_SUMMARY.")
    record = harness.finalize()
    append_trial(output_csv, record)
    return record


def run_file_logger(input_file: Path, base_metadata: Dict[str, Any], output_csv: Path) -> TrialRecord:
    print(f"[+] Reading lines from {input_file}...")
    harness = TrialHarness(base_metadata)
    with input_file.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                harness.ingest_serial_line(line)
    record = harness.finalize()
    append_trial(output_csv, record)
    print(f"[+] Appended trial to {output_csv}")
    return record


def main():
    parser = argparse.ArgumentParser(description="MEP GLP-IoT Trial Logger")
    parser.add_argument("--port", type=str, default="COM5", help="Serial port (e.g. COM5)")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate (default: 115200)")
    parser.add_argument("--trial-id", type=str, required=True, help="Standardized Trial ID (e.g. P01_A1_B1_R01)")
    parser.add_argument("--device-id", type=str, default="esp32-01", help="Device ID (default: esp32-01)")
    parser.add_argument("--arch", type=str, choices=["A1_CENTRALIZED", "A2_EDGE"], default="A2_EDGE")
    parser.add_argument("--net", type=str, choices=["B1", "B2", "B3"], default="B1")
    parser.add_argument("--scenario", type=str, default="S1")
    parser.add_argument("--tmax", type=float, default=1000.0)
    parser.add_argument("--input-file", type=Path, default=None, help="Replay lines from a file instead of live serial")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "data" / "experimental_results.csv")
    args = parser.parse_args()

    base_metadata = {
        "session_id": "EXP_SESS_" + time.strftime("%Y%m%d"),
        "experimental_date": time.strftime("%Y-%m-%d"),
        "trial_id": args.trial_id,
        "block_id": "BLK_CLI",
        "pair_order": "MANUAL",
        "scenario_id": args.scenario,
        "architecture_mode": args.arch,
        "network_condition": args.net,
        "device_id": args.device_id,
        "ground_truth_event": 1 if args.scenario == "S1" else 0,
        "Tmax_ms": args.tmax,
    }

    if args.input_file:
        rec = run_file_logger(args.input_file, base_metadata, args.output)
    else:
        rec = run_serial_logger(args.port, args.baud, base_metadata, args.output)

    if rec:
        print("\n" + "=" * 60)
        print(f"TRIAL RECORD SUMMARY: {rec.to_mapping()['trial_id']}")
        print(f"  Validity: {rec.to_mapping()['trial_valid']} ({rec.to_mapping()['exclusion_reason']})")
        print(f"  Decision Latency (I1): {rec.to_mapping()['I1_T_decision_ms']} ms")
        print(f"  Response Time (I2):    {rec.to_mapping()['I2_T_response_ms']} ms")
        print(f"  Continuity (I3):       {rec.to_mapping()['I3_event_processed']}")
        print(f"  GPIO Mitigation (I4):  {rec.to_mapping()['I4_gpio_mitigation']}")
        print(f"  Physical Feedback:     {rec.to_mapping()['I4_physical_mitigation']}")
        print("=" * 60)


if __name__ == "__main__":
    main()
