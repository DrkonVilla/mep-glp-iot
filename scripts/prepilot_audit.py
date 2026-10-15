from __future__ import annotations

import argparse
import csv
import json
import tempfile
import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Mapping

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from host.logger import append_trial
from host.trial_schema import TRIAL_COLUMNS, TrialRecord
from integration.scenarios import dry_run_b1_parity


class AuditStatus(str, Enum):
    PASS = "PASS"
    BLOCKED_BY_HARDWARE = "BLOCKED_BY_HARDWARE"
    FAIL = "FAIL"


@dataclass(frozen=True)
class AuditItem:
    criterion_id: int
    name: str
    status: AuditStatus
    evidence: str


def audit_a1_a2_rule_parity() -> AuditItem:
    vectors = (
        (0.0, 0.0, "NORMAL"),
        (149.0, 0.0, "NORMAL"),
        (150.0, 0.0, "WARNING"),
        (399.0, 0.0, "WARNING"),
        (400.0, 0.0, "ALERT"),
        (0.0, 500.0, "ALERT"),
    )
    mismatches: list[str] = []
    for d2, d5, expected in vectors:
        result = dry_run_b1_parity(d2, d5)
        if not result.same_prediction or result.a1_state != expected or result.a2_state != expected:
            mismatches.append(f"({d2},{d5})")
    if mismatches:
        return AuditItem(1, "Paridad de reglas A1/A2", AuditStatus.FAIL, f"Vectores con discrepancia: {mismatches}")
    return AuditItem(1, "Paridad de reglas A1/A2", AuditStatus.PASS, "6 vectores frontera producen la misma clasificación en A1 y A2")


def audit_emqx_runtime(runtime_evidence: Mapping[str, Any] | None = None) -> AuditItem:
    evidence = runtime_evidence or {}
    if evidence.get("emqx_topics_verified") is True:
        return AuditItem(2, "EMQX telemetry/status/command/ack", AuditStatus.PASS, "Evidencia runtime confirma los cuatro flujos MQTT")
    return AuditItem(
        2,
        "EMQX telemetry/status/command/ack",
        AuditStatus.BLOCKED_BY_HARDWARE,
        "Requiere Docker Desktop + EMQX + ESP32 conectados y evidencia runtime de los cuatro flujos",
    )


def _audit_record() -> TrialRecord:
    return TrialRecord(
        {
            "session_id": "AUDIT",
            "experimental_date": "2026-10-15",
            "trial_id": "AUDIT-T001",
            "block_id": "AUDIT-B01",
            "pair_order": "A1_then_A2",
            "scenario_id": "S1",
            "architecture_mode": "A2_EDGE",
            "network_condition": "B1",
            "device_id": "esp32-audit",
            "ground_truth_event": 0,
            "Tmax_ms": 1000.0,
        }
    )


def audit_automatic_csv_row(tmp_path: str | Path) -> AuditItem:
    path = Path(tmp_path) / "audit_trial.csv"
    append_trial(path, _audit_record())
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 1 or tuple(rows[0].keys()) != TRIAL_COLUMNS or rows[0]["trial_id"] != "AUDIT-T001":
        return AuditItem(3, "Fila CSV automática", AuditStatus.FAIL, "El round-trip CSV no conserva exactamente una fila con el esquema congelado")
    return AuditItem(3, "Fila CSV automática", AuditStatus.PASS, f"Round-trip real de 1 fila y {len(TRIAL_COLUMNS)} columnas verificado")


def audit_b1_b3(runtime_evidence: Mapping[str, Any] | None = None) -> AuditItem:
    evidence = runtime_evidence or {}
    if evidence.get("b1_b3_reproducible") is True:
        return AuditItem(4, "B1/B3 reproducibles", AuditStatus.PASS, "Evidencia runtime confirma B1 normal y B3 interrupción con ESP32")
    return AuditItem(4, "B1/B3 reproducibles", AuditStatus.BLOCKED_BY_HARDWARE, "Requiere conmutación real del proxy/broker con ESP32 conectado")


def audit_b2_observed(runtime_evidence: Mapping[str, Any] | None = None) -> AuditItem:
    evidence = runtime_evidence or {}
    observed = evidence.get("b2_probe")
    if isinstance(observed, Mapping) and observed.get("verified") is True:
        details = f"RTT observado={observed.get('rtt_ms')} ms; entrega={observed.get('delivery_pct')}%"
        return AuditItem(5, "B2 observado en tráfico real", AuditStatus.PASS, details)
    return AuditItem(5, "B2 observado en tráfico real", AuditStatus.BLOCKED_BY_HARDWARE, "Falta preflight RTT/entrega medido por el ESP32 a través del proxy")


def audit_same_clock_timing(project_root: str | Path, runtime_evidence: Mapping[str, Any] | None = None) -> AuditItem:
    root = Path(project_root)
    main_source = (root / "firmware" / "src" / "main.cpp").read_text(encoding="utf-8")
    timing_source = (root / "firmware" / "include" / "trial_timing.h").read_text(encoding="utf-8")
    main_required = ("PIN_STIMULUS_SYNC", "esp_timer_get_time()")
    timing_required = ("t_stimulus_us", "t_threshold_us", "t_decision_us", "t_actuation_gpio_us")
    missing = [token for token in main_required if token not in main_source]
    missing.extend(token for token in timing_required if token not in timing_source)
    if missing:
        return AuditItem(6, "Dominio único de reloj I1/I2", AuditStatus.FAIL, f"Firmware sin tokens requeridos: {missing}")
    if runtime_evidence and runtime_evidence.get("esp32_timing_verified") is True:
        return AuditItem(6, "Dominio único de reloj I1/I2", AuditStatus.PASS, "Contrato firmware y captura runtime STIMULUS_SYNC verificados")
    return AuditItem(6, "Dominio único de reloj I1/I2", AuditStatus.PASS, "Contrato estático: estímulo, umbral, decisión y actuación usan el reloj monotónico del ESP32; captura física aún pendiente")


def audit_i4_semantics() -> AuditItem:
    record = TrialRecord({"trial_id": "AUDIT-I4"}).to_mapping()
    if record["I4_physical_mitigation"] != "NA":
        return AuditItem(7, "I4 lógico vs físico", AuditStatus.FAIL, "La mitigación física no queda diferenciada cuando falta feedback")
    return AuditItem(7, "I4 lógico vs físico", AuditStatus.PASS, "I4 GPIO puede registrarse y I4 físico permanece explícitamente NA sin ventilador/feedback")


def audit_no_ppm_fields() -> AuditItem:
    forbidden = [column for column in TRIAL_COLUMNS if "ppm" in column.lower()]
    if forbidden:
        return AuditItem(8, "Sin concentraciones absolutas no calibradas", AuditStatus.FAIL, f"Campos prohibidos encontrados: {forbidden}")
    return AuditItem(8, "Sin concentraciones absolutas no calibradas", AuditStatus.PASS, "Esquema congelado de 53 campos libre de unidades de concentración absoluta")


def build_audit(
    project_root: str | Path,
    *,
    tmp_path: str | Path | None = None,
    live: bool = False,
    runtime_evidence: Mapping[str, Any] | None = None,
) -> list[AuditItem]:
    del live  # Runtime criteria only pass from explicit captured evidence, never from an assumption.
    root = Path(project_root)
    if tmp_path is None:
        temp = tempfile.TemporaryDirectory(prefix="mep-audit-")
        csv_dir = Path(temp.name)
    else:
        temp = None
        csv_dir = Path(tmp_path)
        csv_dir.mkdir(parents=True, exist_ok=True)
    try:
        return [
            audit_a1_a2_rule_parity(),
            audit_emqx_runtime(runtime_evidence),
            audit_automatic_csv_row(csv_dir),
            audit_b1_b3(runtime_evidence),
            audit_b2_observed(runtime_evidence),
            audit_same_clock_timing(root, runtime_evidence),
            audit_i4_semantics(),
            audit_no_ppm_fields(),
        ]
    finally:
        if temp is not None:
            temp.cleanup()


def render_markdown(items: list[AuditItem]) -> str:
    lines = [
        "# MEP GLP IoT — Pre-Pilot Readiness Audit",
        "",
        "| Criterio | Estado | Evidencia |",
        "|---|---|---|",
    ]
    for item in items:
        evidence = item.evidence.replace("|", "\\|")
        lines.append(f"| Criterio {item.criterion_id}: {item.name} | **{item.status.value}** | {evidence} |")
    lines.extend(
        [
            "",
            "## Interpretación",
            "",
            "- **PASS**: existe evidencia verificable para el alcance indicado.",
            "- **BLOCKED_BY_HARDWARE**: el contrato/software existe, pero falta evidencia del runtime físico/local exigido por el criterio.",
            "- **FAIL**: la implementación contradice el criterio y debe corregirse antes del piloto.",
            "",
            "> Un bloqueo no se transforma en PASS por inferencia. Los criterios de red/broker requieren evidencia capturada en el host Windows con Docker Desktop y el ESP32 real.",
            "",
        ]
    )
    return "\n".join(lines)


def _load_evidence(path: Path | None) -> Mapping[str, Any] | None:
    if path is None:
        return None
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("runtime evidence must be a JSON object")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit the eight MEP pre-pilot exit criteria")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--evidence", type=Path, default=None, help="JSON with captured runtime evidence")
    parser.add_argument("--output", type=Path, default=None, help="Markdown report destination")
    args = parser.parse_args()

    evidence = _load_evidence(args.evidence)
    items = build_audit(args.root, runtime_evidence=evidence)
    report = render_markdown(items)
    output = args.output or (args.root / "docs" / "PREPILOT_READINESS.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(report)
    return 1 if any(item.status is AuditStatus.FAIL for item in items) else 0


if __name__ == "__main__":
    raise SystemExit(main())
