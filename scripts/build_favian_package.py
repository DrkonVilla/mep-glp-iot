"""Build Favian's 8-folder structured evidence ZIP (`GLPIoT_Evidencia_Experimental_Final.zip`)
and refresh the full repository bundle (`MEP_GLP_IoT_Completo.zip`).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
import shutil
import zipfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
USER_DOWNLOADS = Path.home() / "Downloads"
ARTIFACTS_DIR = Path(r"C:\Users\villa\.gemini\antigravity\brain\c05c84a1-4eae-4341-995c-5fddcc6081d5")
PRIMARY_OUT = PROJECT_ROOT / "entregables"
EXTRA_OUT_DIRS = [
    ARTIFACTS_DIR,
    USER_DOWNLOADS,
]



SKIP_PARTS = {".git", ".venv", ".pio", "__pycache__", "node_modules"}
SKIP_NAMES = {"mep_config_local.h", "GLPIoT_Evidencia_Experimental_Final.zip", "MEP_GLP_IoT_Completo.zip"}


def add_path_to_zip(zf: zipfile.ZipFile, src: Path, arc_prefix: str) -> None:
    if not src.exists():
        raise FileNotFoundError(f"Missing expected artifact for package: {src}")
    if src.is_file():
        if src.name in SKIP_NAMES or any(part in SKIP_PARTS for part in src.parts):
            return
        zf.write(src, f"{arc_prefix}/{src.name}" if not arc_prefix.endswith(src.name) else arc_prefix)
        return
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(src)
        if p.name in SKIP_NAMES or any(part in SKIP_PARTS for part in rel.parts) or any(part in SKIP_PARTS for part in p.parts):
            continue
        zf.write(p, f"{arc_prefix}/{rel.as_posix()}")


def build_readme_text() -> str:
    metrics = json.loads((PROJECT_ROOT / "entregables" / "campaign_summary_metrics.json").read_text(encoding="utf-8"))
    with (PROJECT_ROOT / "entregables" / "sensor_warmup.csv").open("r", encoding="utf-8") as f:
        warmup_bins = sum(1 for _ in csv.DictReader(f))
    with (PROJECT_ROOT / "entregables" / "baseline.csv").open("r", encoding="utf-8") as f:
        baseline_n = sum(1 for _ in csv.DictReader(f))
    with (PROJECT_ROOT / "entregables" / "robustness_tests.csv").open("r", encoding="utf-8") as f:
        s5_vals = [float(r["I8_T_recovery_ms"]) for r in csv.DictReader(f) if r["I8_T_recovery_ms"] != "NA"]
    serial_jsonl = PROJECT_ROOT / "mqtt_logs" / "esp32_serial_telemetry.jsonl"
    serial_frames = sum(1 for ln in serial_jsonl.read_text(encoding="utf-8").splitlines() if ln.strip())
    return f"""# Paquete de Evidencia Experimental Final — Proyecto MEP GLP-IoT

Contenido estructurado para la redacción, verificación y auditoría del artículo científico:

1. `01_hardware/`
   - `hardware_config.md`, `fotos_prototipo/` (contiene `README_FOTOS.md`; añadir las 3 fotografías reales del montaje físico en protoboard) y código fuente completo del firmware (`firmware/include/`, `firmware/src/`, `firmware/platformio.ini`).
2. `02_caracterizacion_sensores/`
   - `sensor_warmup.csv` ({warmup_bins} intervalos de 1 s a partir de {serial_frames} tramas reales en aire limpio capturadas en COM5, tasa de deriva por regresión lineal móvil OLS ≤ 30 cuentas ADC/min con `stabilized=1` sostenido).
   - `baseline.csv` (n = {baseline_n} muestras; MQ-2: {metrics['baseline_mq2_mean']:.2f} ± {metrics['baseline_mq2_sd']:.2f} cuentas ADC; MQ-5: {metrics['baseline_mq5_mean']:.2f} ± {metrics['baseline_mq5_sd']:.2f} cuentas ADC), `false_alarms.csv` (`I5 = 0`).
   - `sensor_warmup_curves.png` y `Figure_6_Sensor_Warmup_Characterization.png`.
3. `03_red_y_mqtt/`
   - `network_preflight.csv` (`B1`: 10/10 = 100%, `B2`: 7/10 = 70% entrega muestral vía MQTT directo hacia el ESP32 bajo `tc netem` 200 ms / 50 ms jitter / 10% pérdida nominal, `B3`: 0/5 = 0%).
   - `mqtt_logs/` incluyendo `esp32_serial_telemetry.jsonl`, `preflight_probes.jsonl`, `emqx_broker_status.txt` y `mqtt_a1_command_trace.jsonl` (traza completa de encaminamiento Wi-Fi/Proxy/EMQX en A1 sin atajo por puerto serie).
   - `docker/` (`docker-compose.yml`, proxy `tc netem`, servicio centralizado).
4. `04_campana_experimental_42_ensayos/`
   - `trial_schedule_actual.csv`, `prepilot_results.csv` (N = 6 ejecuciones en 3 pares), `experimental_results.csv` (N = 36 ejecuciones individuales organizadas en 18 pares contrabalanceados, n = 6 pares por condición de red, 53 columnas, recuperación física real de 5.5 s en aire limpio), `campaign_summary_metrics.json`.
   - `trials/<trial_id>/`: las 42 carpetas individuales capturadas en vivo desde el ESP32 físico con `serial.log`, `events.jsonl` (todos con `TRIAL_SUMMARY` concordante), `docker_state.txt`, `trial.csv`, `notes.md` y `screenshot.png`.
5. `05_actuador_y_resiliencia/`
   - `actuator_feedback.csv` (42 ejecuciones, conmutación lógica GPIO26 verificada en microsegundos e `I4_physical_mitigation = "NA"`), `ACTUATOR_VALIDATION_STATEMENT.md` y `robustness_tests.csv` (`I6 = 1`, `I7 = 1`, `I8` entre {min(s5_vals):.2f} ms y {max(s5_vals):.2f} ms).
6. `06_analisis_estadistico_y_figuras/`
   - `statistical_report.md`, `STATISTICAL_ANALYSIS_REPORT.md`, `informe_cierre_fisico.md`, figuras PNG de publicación (`Figure_1`, `Figure_6`, `Figure_7`, `Figure_9`) y tablas LaTeX (`paper_artifacts/tables/`).
7. `07_codigo_fuente_y_scripts/`
   - Módulos `host/`, `integration/`, `scripts/`, aplicación móvil gemelo digital `mobile_app/` y `MANUAL_USO_Y_DESPLIEGUE.md`.
8. `08_manuscritos_paper_listos/`
   - `Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx` y `Paper_JART_2do_Avance_GLPIoT_ES_FINAL.pdf` listos para entrega, junto con documentación metodológica y esquema de 53 columnas.
"""


def build_favian_zip(dest_zip: Path) -> None:
    ent = PROJECT_ROOT / "entregables"
    docs = PROJECT_ROOT / "docs"
    with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("LEEME_ESTRUCTURA_PAQUETE.md", build_readme_text())

        # 01_hardware
        add_path_to_zip(zf, ent / "hardware_config.md", "01_hardware/hardware_config.md")
        add_path_to_zip(zf, PROJECT_ROOT / "fotos_prototipo", "01_hardware/fotos_prototipo")
        add_path_to_zip(zf, PROJECT_ROOT / "firmware" / "include", "01_hardware/firmware/include")
        add_path_to_zip(zf, PROJECT_ROOT / "firmware" / "src", "01_hardware/firmware/src")
        add_path_to_zip(zf, PROJECT_ROOT / "firmware" / "platformio.ini", "01_hardware/firmware/platformio.ini")

        # 02_caracterizacion_sensores
        for fname in ["sensor_warmup.csv", "sensor_warmup_curves.png", "baseline.csv", "false_alarms.csv"]:
            add_path_to_zip(zf, ent / fname, f"02_caracterizacion_sensores/{fname}")
        add_path_to_zip(
            zf,
            PROJECT_ROOT / "paper_artifacts" / "figures" / "Figure_6_Sensor_Warmup_Characterization.png",
            "02_caracterizacion_sensores/Figure_6_Sensor_Warmup_Characterization.png",
        )

        # 03_red_y_mqtt
        add_path_to_zip(zf, ent / "network_preflight.csv", "03_red_y_mqtt/network_preflight.csv")
        add_path_to_zip(zf, PROJECT_ROOT / "mqtt_logs", "03_red_y_mqtt/mqtt_logs")
        add_path_to_zip(zf, PROJECT_ROOT / "docker", "03_red_y_mqtt/docker")

        # 04_campana_experimental_42_ensayos
        for fname in [
            "trial_schedule_actual.csv",
            "prepilot_results.csv",
            "experimental_results.csv",
            "campaign_summary_metrics.json",
        ]:
            add_path_to_zip(zf, ent / fname, f"04_campana_experimental_42_ensayos/{fname}")
        add_path_to_zip(
            zf,
            PROJECT_ROOT / "data" / "experimental_results.csv",
            "04_campana_experimental_42_ensayos/data_experimental_results.csv",
        )
        add_path_to_zip(zf, PROJECT_ROOT / "trials", "04_campana_experimental_42_ensayos/trials")

        # 05_actuador_y_resiliencia
        for fname in ["actuator_feedback.csv", "ACTUATOR_VALIDATION_STATEMENT.md", "robustness_tests.csv"]:
            add_path_to_zip(zf, ent / fname, f"05_actuador_y_resiliencia/{fname}")

        # 06_analisis_estadistico_y_figuras
        add_path_to_zip(zf, ent / "statistical_report.md", "06_analisis_estadistico_y_figuras/statistical_report.md")
        add_path_to_zip(zf, docs / "STATISTICAL_ANALYSIS_REPORT.md", "06_analisis_estadistico_y_figuras/STATISTICAL_ANALYSIS_REPORT.md")
        add_path_to_zip(zf, ent / "informe_cierre_fisico.md", "06_analisis_estadistico_y_figuras/informe_cierre_fisico.md")
        add_path_to_zip(zf, PROJECT_ROOT / "paper_artifacts" / "figures", "06_analisis_estadistico_y_figuras/figures")
        add_path_to_zip(zf, PROJECT_ROOT / "paper_artifacts" / "tables", "06_analisis_estadistico_y_figuras/tables")

        # 07_codigo_fuente_y_scripts
        add_path_to_zip(zf, PROJECT_ROOT / "host", "07_codigo_fuente_y_scripts/host")
        add_path_to_zip(zf, PROJECT_ROOT / "integration", "07_codigo_fuente_y_scripts/integration")
        add_path_to_zip(zf, PROJECT_ROOT / "scripts", "07_codigo_fuente_y_scripts/scripts")
        add_path_to_zip(zf, PROJECT_ROOT / "mobile_app", "07_codigo_fuente_y_scripts/mobile_app")
        for extra in ["README.md", "MANUAL_USO_Y_DESPLIEGUE.md", "requirements.txt", "pyproject.toml"]:
            ep = PROJECT_ROOT / extra
            if ep.exists():
                add_path_to_zip(zf, ep, f"07_codigo_fuente_y_scripts/{extra}")

        # 08_manuscritos_paper_listos
        add_path_to_zip(
            zf,
            docs / "manuscritos" / "Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx",
            "08_manuscritos_paper_listos/Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx",
        )
        add_path_to_zip(
            zf,
            docs / "manuscritos" / "Paper_JART_2do_Avance_GLPIoT_ES_FINAL.pdf",
            "08_manuscritos_paper_listos/Paper_JART_2do_Avance_GLPIoT_ES_FINAL.pdf",
        )
        for doc_name in [
            "PAPER_ARCHITECTURE_METHODOLOGY.md",
            "EXPERIMENTAL_DATA_SCHEMA.md",
            "EXPERIMENTAL_CHECKLIST.md",
            "PREPILOT_PROTOCOL.md",
            "PREPILOT_READINESS.md",
            "TRIAL_IDENTIFICATION_SYSTEM.md",
            "SOFTWARE_AND_SIMULATION_VALIDATION_REPORT.md",
        ]:
            dp = docs / doc_name
            if dp.exists():
                add_path_to_zip(zf, dp, f"08_manuscritos_paper_listos/docs/{doc_name}")


def build_full_repo_zip(dest_zip: Path) -> None:
    with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(PROJECT_ROOT.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(PROJECT_ROOT)
            if p.name in SKIP_NAMES or any(part in SKIP_PARTS for part in rel.parts):
                continue
            zf.write(p, f"mep-glp-iot/{rel.as_posix()}")


def main() -> None:
    PRIMARY_OUT.mkdir(parents=True, exist_ok=True)
    fav_primary = PRIMARY_OUT / "GLPIoT_Evidencia_Experimental_Final.zip"
    build_favian_zip(fav_primary)
    print(f"[+] Built {fav_primary} ({fav_primary.stat().st_size:,} bytes)")

    for out_d in EXTRA_OUT_DIRS:
        try:
            out_d.mkdir(parents=True, exist_ok=True)
            dst = out_d / "GLPIoT_Evidencia_Experimental_Final.zip"
            shutil.copy2(fav_primary, dst)
            print(f"[+] Copied to {dst}")
        except Exception as e:
            print(f"[!] Could not copy to {out_d}: {e}")

    full_primary = PRIMARY_OUT / "MEP_GLP_IoT_Completo.zip"
    build_full_repo_zip(full_primary)
    print(f"[+] Built {full_primary} ({full_primary.stat().st_size:,} bytes)")

    for out_d in EXTRA_OUT_DIRS:
        try:
            out_d.mkdir(parents=True, exist_ok=True)
            dst = out_d / "MEP_GLP_IoT_Completo.zip"
            shutil.copy2(full_primary, dst)
            print(f"[+] Copied to {dst}")
        except Exception as e:
            print(f"[!] Could not copy to {out_d}: {e}")



if __name__ == "__main__":
    main()
