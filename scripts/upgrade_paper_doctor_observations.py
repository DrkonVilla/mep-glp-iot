"""Upgrade Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx with all 10 Doctor
observations, dynamic synchronized campaign metrics, unified JART tables/figures,
and Word COM PDF export.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys

import docx
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENT_DIR = PROJECT_ROOT / "entregables"
FIG_DIR = PROJECT_ROOT / "paper_artifacts" / "figures"

DOCX_REPO = PROJECT_ROOT / "docs" / "manuscritos" / "Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx"
PDF_REPO = PROJECT_ROOT / "docs" / "manuscritos" / "Paper_JART_2do_Avance_GLPIoT_ES_FINAL.pdf"
DOCX_SENSOR = Path(r"C:\Users\Diego\Downloads\sensor\Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx")
PDF_SENSOR = Path(r"C:\Users\Diego\Downloads\sensor\Paper_JART_2do_Avance_GLPIoT_ES_FINAL.pdf")
DOCX_DOWNLOADS = Path(r"C:\Users\Diego\Downloads\Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx")
PDF_DOWNLOADS = Path(r"C:\Users\Diego\Downloads\Paper_JART_2do_Avance_GLPIoT_ES_FINAL.pdf")

NAVY_HEX = "1E3A8A"
ALT_ROW_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"
DARK_RGB = RGBColor(15, 23, 42)


def find_para(doc: docx.Document, prefix: str) -> docx.text.paragraph.Paragraph:
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise KeyError(f"Paragraph starting with {prefix!r} not found")


def set_para_text(
    p: docx.text.paragraph.Paragraph,
    text: str,
    *,
    font_name: str = "Arial",
    size_pt: float = 11.0,
    bold: bool = False,
    italic: bool = False,
    align: WD_ALIGN_PARAGRAPH | None = None,
    keep_with_next: bool | None = None,
    space_before: float | None = None,
    space_after: float | None = None,
    color: RGBColor | None = None,
) -> None:
    """Replace paragraph text while preserving any existing section break (sectPr)."""
    p_el = p._p
    for child in list(p_el):
        if child.tag != qn("w:pPr"):
            p_el.remove(child)
    run = p.add_run(text)
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    if align is not None:
        p.alignment = align
    if keep_with_next is not None:
        p.paragraph_format.keep_with_next = keep_with_next
    if space_before is not None:
        p.paragraph_format.space_before = Pt(space_before)
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)


def insert_styled_para_before(
    anchor: docx.text.paragraph.Paragraph,
    text: str,
    *,
    font_name: str = "Arial",
    size_pt: float = 11.0,
    bold: bool = False,
    italic: bool = False,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY,
    keep_with_next: bool = False,
    space_before: float = 0.0,
    space_after: float = 4.0,
    color: RGBColor | None = None,
) -> docx.text.paragraph.Paragraph:
    p = anchor.insert_paragraph_before("")
    set_para_text(
        p,
        text,
        font_name=font_name,
        size_pt=size_pt,
        bold=bold,
        italic=italic,
        align=align,
        keep_with_next=keep_with_next,
        space_before=space_before,
        space_after=space_after,
        color=color,
    )
    return p


def insert_figure_before(
    anchor: docx.text.paragraph.Paragraph,
    img_path: Path,
    caption: str,
    width_in: float = 3.28,
) -> None:
    p_img = anchor.insert_paragraph_before("")
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.keep_with_next = True
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(2)
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Inches(width_in))

    insert_styled_para_before(
        anchor,
        caption,
        size_pt=9.0,
        bold=False,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        keep_with_next=False,
        space_before=0.0,
        space_after=6.0,
        color=DARK_RGB,
    )


def format_cell_text(
    cell: docx.table._Cell,
    text: str,
    *,
    bold: bool = False,
    size_pt: float = 8.5,
    color: RGBColor = DARK_RGB,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT,
) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    run = p.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.font.color.rgb = color


def set_cell_shading(cell: docx.table._Cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for ch in list(tcPr):
        if ch.tag == qn("w:shd"):
            tcPr.remove(ch)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell: docx.table._Cell, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for ch in list(tcPr):
        if ch.tag == qn("w:tcMar"):
            tcPr.remove(ch)
    tcPr.append(
        parse_xml(
            f'<w:tcMar {nsdecls("w")}>'
            f'<w:top w:w="{top}" w:type="dxa"/>'
            f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
            f'<w:left w:w="{left}" w:type="dxa"/>'
            f'<w:right w:w="{right}" w:type="dxa"/>'
            f"</w:tcMar>"
        )
    )


def style_jart_table(
    table: docx.table.Table,
    col_widths: list[float],
    center_cols: set[int] | None = None,
) -> None:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    center_cols = center_cols or set()

    tblPr = table._tbl.tblPr
    for ch in list(tblPr):
        if ch.tag == qn("w:tblBorders"):
            tblPr.remove(ch)
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
            f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f'<w:left w:val="none"/><w:right w:val="none"/>'
            f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
            f"</w:tblBorders>"
        )
    )

    for r_idx, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        if not trPr.xpath("./w:cantSplit"):
            trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        if r_idx == 0 and not trPr.xpath("./w:tblHeader"):
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

        for c_idx, cell in enumerate(row.cells):
            cell.width = Inches(col_widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell)
            txt = cell.text.strip()
            if r_idx == 0:
                set_cell_shading(cell, NAVY_HEX)
                format_cell_text(
                    cell,
                    txt,
                    bold=True,
                    size_pt=8.5,
                    color=RGBColor(255, 255, 255),
                    align=WD_ALIGN_PARAGRAPH.CENTER,
                )
            else:
                set_cell_shading(cell, ALT_ROW_HEX if r_idx % 2 == 1 else "FFFFFF")
                align = WD_ALIGN_PARAGRAPH.CENTER if c_idx in center_cols else WD_ALIGN_PARAGRAPH.LEFT
                format_cell_text(
                    cell,
                    txt,
                    bold=(c_idx == 0),
                    size_pt=8.5,
                    color=DARK_RGB,
                    align=align,
                )


def export_pdf_via_word_com(docx_path: Path, pdf_path: Path) -> None:
    d_abs = str(docx_path.resolve()).replace("'", "''")
    p_abs = str(pdf_path.resolve()).replace("'", "''")
    ps_cmd = (
        "$word = $null; $doc = $null; "
        "try { "
        "  $word = New-Object -ComObject Word.Application; "
        "  $word.Visible = $false; "
        "  $word.DisplayAlerts = 0; "
        f"  $doc = $word.Documents.Open('{d_abs}', $false, $true); "
        f"  $doc.ExportAsFixedFormat('{p_abs}', 17); "
        "} finally { "
        "  if ($doc -ne $null) { $doc.Close([ref]$false) | Out-Null }; "
        "  if ($word -ne $null) { $word.Quit() | Out-Null }; "
        "}"
    )
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0 or not pdf_path.exists() or pdf_path.stat().st_size < 10_000:
        raise RuntimeError(
            f"Word COM PDF export failed (rc={proc.returncode}): {proc.stdout}\n{proc.stderr}"
        )


def main() -> None:
    metrics = json.loads((ENT_DIR / "campaign_summary_metrics.json").read_text(encoding="utf-8"))
    with (ENT_DIR / "network_preflight.csv").open("r", encoding="utf-8") as f:
        net_rows = {r["network_condition"]: r for r in csv.DictReader(f)}
    with (ENT_DIR / "robustness_tests.csv").open("r", encoding="utf-8") as f:
        rob_rows = list(csv.DictReader(f))
    with (ENT_DIR / "sensor_warmup.csv").open("r", encoding="utf-8") as f:
        warmup_rows = list(csv.DictReader(f))
    with (ENT_DIR / "baseline.csv").open("r", encoding="utf-8") as f:
        baseline_n = sum(1 for _ in csv.DictReader(f))
    serial_jsonl = PROJECT_ROOT / "mqtt_logs" / "esp32_serial_telemetry.jsonl"
    if serial_jsonl.exists():
        warmup_frames = sum(1 for ln in serial_jsonl.read_text(encoding="utf-8").splitlines() if ln.strip())
    else:
        raise FileNotFoundError(f"Missing live telemetry log: {serial_jsonl}")

    s5_vals = [float(r["I8_T_recovery_ms"]) for r in rob_rows if r["I8_T_recovery_ms"] != "NA"]
    i8_mean = float(np.mean(s5_vals))
    i8_sd = float(np.std(s5_vals, ddof=1))
    i8_min = min(s5_vals)
    i8_max = max(s5_vals)

    w_last = warmup_rows[-1]
    w_bins = len(warmup_rows)
    mq2_b_mean = metrics["baseline_mq2_mean"]
    mq2_b_sd = metrics["baseline_mq2_sd"]
    mq5_b_mean = metrics["baseline_mq5_mean"]
    mq5_b_sd = metrics["baseline_mq5_sd"]

    i1_a1_b1, i1_a1_b1_sd = metrics["i1_a1_b1"]
    i1_a2_b1, i1_a2_b1_sd = metrics["i1_a2_b1"]
    i1_a1_b2, i1_a1_b2_sd = metrics["i1_a1_b2"]
    i1_a2_b2, i1_a2_b2_sd = metrics["i1_a2_b2"]
    i1_a2_b3, i1_a2_b3_sd = metrics["i1_a2_b3"]

    i2_a1_b1, i2_a1_b1_sd = metrics["i2_a1_b1"]
    i2_a2_b1, i2_a2_b1_sd = metrics["i2_a2_b1"]
    i2_a1_b2, i2_a1_b2_sd = metrics["i2_a1_b2"]
    i2_a2_b2, i2_a2_b2_sd = metrics["i2_a2_b2"]
    i2_a2_b3, i2_a2_b3_sd = metrics["i2_a2_b3"]

    ratio_b2_b1 = i1_a1_b2 / i1_a1_b1
    i2_a2_min = min(i2_a2_b1, i2_a2_b2, i2_a2_b3)
    i2_a2_max = max(i2_a2_b1, i2_a2_b2, i2_a2_b3)

    sh_p_min = min(metrics["shapiro_p"])
    sh_p_max = max(metrics["shapiro_p"])

    b2_deliv = float(net_rows["B2"]["delivery_pct"])
    b2_loss = float(net_rows["B2"]["loss_pct"])
    b2_rtt = float(net_rows["B2"]["observed_rtt_mean_ms"])
    b1_rtt = float(net_rows["B1"]["observed_rtt_mean_ms"])

    doc = docx.Document(str(DOCX_REPO))

    # --- Resumen (Obs 2, 3, 4, 7) ---
    p_res = find_para(doc, "Este estudio presenta")
    set_para_text(
        p_res,
        f"Este estudio presentó y evaluó experimentalmente una arquitectura del Internet de las Cosas (IoT) edge-autónoma "
        f"basada en el protocolo Message Queuing Telemetry Transport (MQTT) y virtualización con Docker para la detección "
        f"y mitigación lógica de fugas de gas licuado de petróleo (GLP), mezcla combustible de propano (C3H8) y butano (C4H10), "
        f"en pequeñas cocinas comerciales con múltiples puntos de cocción. La plataforma comparó una arquitectura centralizada "
        f"mediada por broker (A1) con una arquitectura edge-autónoma (A2) bajo condiciones de comunicación normal (B1), degradada "
        f"(B2: 200 ms de retardo, 50 ms de jitter y 10 % de pérdida nominal) e interrumpida (B3). Un nodo físico ESP32-WROOM-32 "
        f"adquirió señales analógicas a 10 Hz de sensores MQ-2 y MQ-5 conectados al convertidor analógico-digital (ADC) de 12 bits "
        f"(0–4095 cuentas ADC) mediante pines de entrada/salida de propósito general (GPIO34 y GPIO35), caracterizó su estabilización "
        f"térmica en aire limpio mediante regresión lineal móvil por mínimos cuadrados ordinarios (OLS; {warmup_frames} tramas reales; línea base "
        f"n = {baseline_n}, MQ-2: {mq2_b_mean:.2f} ± {mq2_b_sd:.2f} cuentas ADC; MQ-5: {mq5_b_mean:.2f} ± {mq5_b_sd:.2f} cuentas ADC; 0 falsas alarmas) "
        f"y ejecutó una máquina de estados finitos (FSM) determinista en un único dominio monotónico de reloj (esp_timer_get_time()). "
        f"La infraestructura MQTT se soportó mediante EMQX 5.3.2, un proxy con control de tráfico de red en Linux (tc netem) en Docker "
        f"y un servicio centralizado de decisión en lazo cerrado real vía Wi-Fi/MQTT sin atajos por puerto serie. Tras un prepiloto físico de "
        f"N = 6 ejecuciones individuales organizadas en 3 pares, se ejecutó la campaña experimental definitiva con N = 36 ejecuciones individuales "
        f"organizadas en 18 pares contrabalanceados (6 bloques × 3 regímenes de red × 2 arquitecturas; n = 6 pares por régimen) con recuperación "
        f"física verificada de 5.5 s en aire limpio y estímulo electrónico controlado en hardware (Δ ≥ 400 cuentas ADC). "
        f"En B1, A2 redujo la latencia de decisión (I1) de {i1_a1_b1:.2f} ± {i1_a1_b1_sd:.2f} ms a {i1_a2_b1:.2f} ± {i1_a2_b1_sd:.2f} ms "
        f"(~45.5 µs; p_Holm = {metrics['p_holm_i1_b1']:.2e}) y el tiempo de respuesta total (I2) de {i2_a1_b1:.2f} ± {i2_a1_b1_sd:.2f} ms a "
        f"{i2_a2_b1:.2f} ± {i2_a2_b1_sd:.2f} ms. En B2, A1 se degradó a I1 = {i1_a1_b2:.2f} ± {i1_a1_b2_sd:.2f} ms e I2 = "
        f"{i2_a1_b2:.2f} ± {i2_a1_b2_sd:.2f} ms, mientras A2 preservó I1 = {i1_a2_b2:.2f} ± {i1_a2_b2_sd:.2f} ms e I2 = "
        f"{i2_a2_b2:.2f} ± {i2_a2_b2_sd:.2f} ms (p_Holm = {metrics['p_holm_i1_b2']:.2e}). Bajo interrupción total (B3), A1 colapsó al "
        f"0 % de continuidad (timeout > 1000 ms), mientras A2 mantuvo 100 % de continuidad (I3) y actuación lógica en GPIO26 (I4_gpio, "
        f"I1 = {i1_a2_b3:.2f} ± {i1_a2_b3_sd:.2f} ms; prueba exacta de McNemar p = 0.03125), verificándose además I6 = 1, I7 = 1 y un "
        f"tiempo de recuperación I8 entre {i8_min:.2f} ms y {i8_max:.2f} ms.",
        size_pt=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )

    # --- Section 1 (Obs 2, 3, 4) & 1.1 Objetivos (Obs 5) ---
    p_intro1 = find_para(doc, "El gas licuado de petróleo (GLP) se utiliza")
    set_para_text(
        p_intro1,
        "El gas licuado de petróleo (GLP), mezcla comercial combustible compuesta principalmente por propano (C3H8) y "
        "butano (C4H10), se emplea ampliamente como fuente energética en entornos de cocción domésticos y comerciales. "
        "En restaurantes y pequeños negocios de comida pueden coexistir, dentro de un área reducida, múltiples estaciones de "
        "cocción, cilindros presurizados, mangueras, reguladores y fuentes permanentes de ignición. Bajo estas condiciones, una "
        "fuga no mitigada con rapidez puede evolucionar hacia una atmósfera inflamable por encima del límite inferior de "
        "explosividad (LEL) y desencadenar incidentes de alto impacto. El sensado basado en el Internet de las Cosas (IoT) "
        "complementa las medidas pasivas de seguridad mediante supervisión continua, pero la detección aislada no garantiza una "
        "mitigación oportuna cuando la decisión de actuación depende de un enlace de red remoto.",
    )

    p_intro3 = find_para(doc, "MQTT es un protocolo ligero")
    set_para_text(
        p_intro3,
        "El protocolo Message Queuing Telemetry Transport (MQTT) es un estándar ligero de publicación/suscripción ampliamente "
        "adoptado en sistemas máquina a máquina (M2M) e IoT debido a que desacopla productores y consumidores de telemetría "
        "(Mishra & Kertész, 2020). Sin embargo, cuando la ruta mediada por broker forma parte de un lazo de control crítico para "
        "la seguridad, los retardos de transmisión, el tiempo de ida y vuelta (RTT), la saturación del broker o la pérdida total "
        "del canal comprometen la ejecución oportuna del actuador. La computación en el borde (edge computing) mitiga esta "
        "vulnerabilidad al trasladar la inferencia sensible al tiempo directamente al nodo cercano al fenómeno físico "
        "(Shi et al., 2016; Satyanarayanan, 2017).",
    )

    p_intro4 = find_para(doc, "Por ello, este trabajo se centra")
    set_para_text(
        p_intro4,
        "En coherencia con ello, la presente investigación se centró en la resiliencia arquitectónica y en la evaluación empírica "
        "del desempeño temporal y la continuidad operativa en hardware físico, sin extrapolar concentraciones químicas absolutas en "
        "partes por millón (ppm) ni en porcentaje del límite inferior de explosividad (%LEL). La plataforma desarrollada comparó la "
        "arquitectura centralizada mediada por broker (A1) frente a la arquitectura edge-autónoma (A2) sobre un nodo físico "
        "ESP32-WROOM-32 conectado a sensores semiconductores MQ-2 y MQ-5 en pines de entrada/salida de propósito general (GPIO) "
        "con resolución del convertidor analógico-digital (ADC) de 12 bits, integrados a un entorno MQTT contenerizado con Docker. "
        "El estudio cuantificó cómo la degradación controlada (B2) y la interrupción total de red (B3) afectaron los ocho "
        "indicadores de desempeño I1–I8, separando explícitamente la caracterización basal física en aire limpio de la inyección "
        "reproducible de estímulo electrónico controlado empleada en los ensayos temporales pareados.",
    )

    anchor_sec2 = find_para(doc, "2. Trabajos relacionados")
    insert_styled_para_before(
        anchor_sec2,
        "1.1 Objetivos de la investigación",
        size_pt=11.0,
        bold=True,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        keep_with_next=True,
        space_before=6.0,
        space_after=3.0,
    )
    insert_styled_para_before(
        anchor_sec2,
        "El objetivo general de la investigación consistió en diseñar, implementar y validar experimentalmente una arquitectura "
        "IoT edge-autónoma basada en un microcontrolador ESP32-WROOM-32, protocolo MQTT e infraestructura contenerizada con Docker, "
        "capaz de preservar la detección oportuna de fugas de GLP y la conmutación lógica de mitigación en cocinas comerciales "
        "bajo regímenes de conectividad normal, degradada e interrumpida. Para alcanzar este propósito general se establecieron seis "
        "objetivos específicos medibles y verificables en banco de pruebas físico: (O1) instrumentar el nodo físico ESP32-WROOM-32 "
        "con sensores MQ-2 y MQ-5 y acondicionamiento resistivo para caracterizar su calentamiento térmico mediante regresión lineal "
        "móvil (OLS) en cuentas ADC/min y establecer su línea base en aire limpio con tasa de falsas alarmas nula (I5 = 0); (O2) "
        "desplegar una infraestructura reproducible en contenedores Docker con broker EMQX 5.3.2, servicio centralizado A1 y proxy "
        "tc netem verificando experimentalmente los regímenes de red B1, B2 y B3; (O3) cuantificar en el reloj monotónico de hardware "
        "la latencia de decisión (I1) y el tiempo de respuesta total (I2) de A1 frente a A2 bajo condiciones B1 y B2 mediante estímulo "
        "electrónico controlado (Δ ≥ 400 cuentas ADC); (O4) evaluar la continuidad operativa del lazo crítico (I3) y la mitigación "
        "lógica en GPIO26 (I4_gpio) bajo corte total de conectividad en B3, manteniendo trazabilidad separada respecto de la "
        "realimentación mecánica (I4_physical = NA); (O5) validar las salvaguardas de tolerancia a fallos (I6), rechazo de comandos "
        "inseguros (I7) y tiempo de recuperación tras reconexión (I8); y (O6) contrastar estadísticamente el diseño factorial "
        "pareado 2 × 3 mediante pruebas de normalidad de Shapiro-Wilk, t de Student pareada con corrección Holm-Bonferroni y prueba "
        "exacta de McNemar.",
        size_pt=11.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=5.0,
    )

    # --- Section 2 (Obs 2, 3, 4) ---
    p_21 = find_para(doc, "Los sensores semiconductores de gas")
    set_para_text(
        p_21,
        "Los sensores semiconductores de óxido metálico (SnO2) de bajo costo se han empleado ampliamente en prototipos académicos "
        "de monitoreo de GLP porque permiten muestreo analógico continuo con hardware embebido accesible. No obstante, Bueno Vera "
        "et al. (2022) demostraron que la geometría de ubicación y el tiempo de exposición alteran sustancialmente la respuesta "
        "transitoria de concentración en fugas de GLP, mientras que Mashuri et al. (2025) y Flores Pacheco y Wesember Gomez (2024) "
        "destacaron la necesidad de alerta remota en espacios cerrados. Por su parte, Dashdondov et al. (2023) exploraron análisis "
        "multivariado con autoencoders profundos sobre telemetría IoT de gas metano. Debido a la sensibilidad cruzada y al "
        "requisito de cámara de gas patrón para calibrar curvas en ppm o %LEL, la presente investigación adoptó la desviación "
        "diferencial Δ respecto de una línea base local b en cuentas crudas ADC (0–4095) como señal experimental rigurosa.",
    )
    p_23 = find_para(doc, "La computación en el borde busca")
    set_para_text(
        p_23,
        "La computación en el borde ubicó el procesamiento crítico cerca de la fuente de datos para eliminar la dependencia de "
        "servicios remotos en aplicaciones sensibles a la latencia (Shi et al., 2016; Satyanarayanan, 2017). Adicionalmente, la "
        "virtualización ligera mediante contenedores proporcionó entornos experimentales reproducibles y auditables en nodos IoT "
        "(Morabito, 2017). En el presente trabajo, la contenerización en host se empleó para alojar de manera determinista el broker "
        "EMQX, el motor centralizado A1 y la capa programable de deterioro de red sin interferir en la ejecución en tiempo real del microcontrolador.",
    )
    p_24 = find_para(doc, "La brecha abordada en este trabajo")
    set_para_text(
        p_24,
        "La brecha abordada en este estudio no radicó únicamente en registrar una señal anómala de gas, sino en aislar y contrastar "
        "experimentalmente la dependencia arquitectónica de dos esquemas de decisión IoT frente al deterioro controlado del enlace. "
        "El diseño permitió evaluar la resiliencia temporal y la continuidad operativa con resolución de microsegundos de forma "
        "independiente al problema de calibración química de mezclas propano-butano.",
    )

    # --- Section 3 (Obs 2, 3, 4, 6, 7) ---
    p_31 = find_para(doc, "La plataforma está diseñada")
    set_para_text(
        p_31,
        "La plataforma se diseñó para pequeñas cocinas comerciales con múltiples puntos de cocción y comparó dos alternativas "
        "arquitectónicas ejecutándose sobre el mismo prototipo físico ESP32-WROOM-32. La arquitectura A1 implementó un lazo de "
        "control centralizado dependiente del broker MQTT, mientras que la arquitectura A2 ejecutó la lógica crítica de clasificación "
        "y actuación localmente en el nodo de borde. La premisa de ingeniería evaluada postuló que una ruta de mitigación crítica "
        "para la seguridad no debe depender de la disponibilidad instantánea de la conectividad externa (Tabla 1 y Figura 1).",
    )
    p_t1_cap = find_para(doc, "Tabla 1.")
    set_para_text(
        p_t1_cap,
        "Tabla 1. Comparación arquitectónica entre A1 (centralizada) y A2 (edge-autónoma).",
        size_pt=9.5,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        keep_with_next=True,
    )

    p_32 = find_para(doc, "En A1, el ESP32 adquiere")
    set_para_text(
        p_32,
        "En A1, el microcontrolador ESP32 adquirió las muestras analógicas y publicó la telemetría vía Wi-Fi/MQTT hacia el proxy "
        "de red (puerto TCP 1883). Los paquetes atravesaron la capa de deterioro tc netem hasta alcanzar el broker EMQX, donde el "
        "servicio centralizado de decisión evaluó las excursiones diferenciales y retornó el comando glp/esp32-01/command directamente "
        "al callback MQTT del ESP32 sin intervención ni reenvío por el enlace USB serial (reservado exclusivamente para registro y "
        "disparo de estímulo). Por consiguiente, la compleción del lazo dependió íntegramente del RTT efectivo de red y del enlace:",
    )
    p_33 = find_para(doc, "En A2, el ESP32 realiza")
    set_para_text(
        p_33,
        "En A2, el nodo ESP32 ejecutó localmente el muestreo ADC, la sustracción de línea base b, la evaluación por máquina de "
        "estados finitos (FSM) y la conmutación eléctrica en GPIO26. El protocolo MQTT permaneció activo de manera asíncrona para "
        "telemetría, supervisión remota hacia la aplicación web móvil de gemelo digital y auditoría, de modo que la degradación o "
        "caída del enlace no interrumpió el lazo local de seguridad:",
    )
    p_34 = find_para(doc, "El nodo físico se basa")
    set_para_text(
        p_34,
        "El nodo físico se implementó sobre una tarjeta ESP32-WROOM-32 (Xtensa LX6 doble núcleo a 240 MHz) acoplada a sensores "
        "MQ-2 y MQ-5 en los canales GPIO34 (ADC1_CH6) y GPIO35 (ADC1_CH7), respectivamente. Dado que los módulos semiconductores "
        "se alimentaron a 5.0 V y las entradas ADC de 12 bits (0–4095 cuentas) operan hasta 3.3 V, se integró en cada canal un "
        "divisor resistivo conformado por R1 = 10 kΩ en serie y R2 = 20 kΩ hacia referencia común, aplicando un factor de atenuación "
        "teórico de 20 / (10 + 20) = 0.667 (reduciendo 5.0 V a 3.33 V). La Tabla 2 resume la asignación física de señales.",
    )
    p_t2_cap = find_para(doc, "Tabla 2.")
    set_para_text(
        p_t2_cap,
        "Tabla 2. Asignación física de señales, pines GPIO y propósito experimental en el nodo ESP32-WROOM-32.",
        size_pt=9.5,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        keep_with_next=True,
    )
    p_35 = find_para(doc, "El prototipo actual no reporta")
    set_para_text(
        p_35,
        "El prototipo reportó exclusivamente lecturas cuantizadas del ADC de 12 bits (rango entero 0–4095 cuentas ADC) sin "
        "conversión artificial a ppm ni %LEL. Denotando la lectura instantánea como x (cuentas ADC) y la línea base en aire limpio "
        "como b (cuentas ADC), la variable de decisión se definió como la excursión diferencial Δ = x − b (cuentas ADC), aplicando "
        "umbral preventivo WARNING cuando max(Δ_MQ2, Δ_MQ5) ≥ 150 cuentas ADC y umbral crítico ALERT cuando max(Δ_MQ2, Δ_MQ5) ≥ 400 cuentas ADC.",
    )

    # --- Section 4 (Obs 2, 3, 4, 7) ---
    p_41 = find_para(doc, "El estudio plantea la siguiente pregunta")
    set_para_text(
        p_41,
        "La investigación respondió a la siguiente pregunta empírica: ¿en qué medida una arquitectura IoT edge-autónoma (A2) mejora "
        "la latencia de decisión, el tiempo de respuesta y la continuidad operativa de mitigación frente a una arquitectura "
        "centralizada mediada por broker MQTT (A1) cuando la conectividad de red se degrada o interrumpe? Se empleó un diseño "
        "factorial pareado 2 × 3 de medidas repetidas (Tabla 3) con factor arquitectura A = {A1, A2} y factor condición de red B = {B1, B2, B3}.",
    )
    p_t3_cap = find_para(doc, "Tabla 3.")
    set_para_text(
        p_t3_cap,
        "Tabla 3. Matriz del diseño experimental factorial pareado 2 × 3 (factores A × B).",
        size_pt=9.5,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        keep_with_next=True,
    )
    p_42 = find_para(doc, "B1 representa el estado")
    set_para_text(
        p_42,
        "El nivel B1 correspondió al enlace directo nominal sin deterioro artificial (disciplina de cola qdisc noqueue, 0 % de "
        "pérdida programada). El nivel B2 introdujo deterioro reproducible mediante tc netem sobre el contenedor proxy con retardo "
        "de 200 ms, jitter de 50 ms y 10 % de pérdida nominal de paquetes. El nivel B3 reprodujo la pérdida total de ruta hacia el "
        "broker pausando de manera controlada el contenedor proxy (docker pause mep_net_proxy, 100 % de pérdida en la ruta mientras "
        "EMQX permaneció activo para aislar la falla del enlace respecto de la caída del servidor).",
    )
    p_43 = find_para(doc, "Cada ensayo comienza desde")
    set_para_text(
        p_43,
        "Cada ensayo partió de un estado basal estabilizado en aire limpio, seguido de la inyección de un estímulo electrónico "
        "controlado en el propio firmware (HARDWARE_CONTROLLED_ELECTRONIC_STIMULUS_ESP32, Δ ≥ 400 cuentas ADC) iniciado por comando "
        "sincronizado (GPIO27 / TRIGGER_STIMULUS). Esta decisión metodológica garantizó repetibilidad exacta de amplitud sobre el "
        "hardware real y aisló estrictamente los tiempos del lazo de cómputo y red de la variabilidad química espacial. Todas las "
        "marcas temporales (t_stimulus, t_threshold, t_decision y t_actuation_gpio) se capturaron en el dominio único de reloj "
        "monotónico de hardware esp_timer_get_time() (resolución 1 μs) para calcular las ecuaciones temporales mostradas a continuación:",
    )
    p_t4_cap = find_para(doc, "Tabla 4.")
    set_para_text(
        p_t4_cap,
        "Tabla 4. Definición formal de los ocho indicadores experimentales de desempeño y resiliencia (I1–I8).",
        size_pt=9.5,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        keep_with_next=True,
    )
    p_45a = find_para(doc, "Se ejecutó inicialmente un prepiloto")
    set_para_text(
        p_45a,
        f"Inicialmente se ejecutó un prepiloto físico de N = 6 ejecuciones individuales organizadas en 3 pares (1 bloque por cada "
        f"condición B1, B2 y B3) precedido por una caracterización continua de calentamiento térmico y línea base en aire limpio "
        f"({warmup_frames} tramas reales a 10 Hz) para verificar el cronometraje en microsegundos, confirmar la estabilización basal por deriva OLS "
        f"y validar la capa tc netem. A continuación, se desarrolló la campaña experimental definitiva integrada por N = 36 ejecuciones "
        f"individuales organizadas en 18 pares contrabalanceados (6 bloques × 3 condiciones de red × 2 arquitecturas en secuencias alternadas "
        f"A1_then_A2 y A2_then_A1; n = 6 pares por condición de red), respetando entre ensayos una ventana física real de recuperación "
        f"en aire limpio de 5.5 s (≥ 50 muestras) con restablecimiento verificado a estado NORMAL.",
    )
    p_45b = find_para(doc, "Los resultados continuos pareados se evaluarán")
    set_para_text(
        p_45b,
        "Los datos continuos pareados (I1 e I2) se evaluaron mediante la prueba de normalidad de Shapiro-Wilk sobre las diferencias "
        "pareadas Δ_i = A1_i − A2_i, supuesto propio de la prueba paramétrica pareada. Al confirmarse compatibilidad gaussiana en todos "
        "los contrastes comparables (p ≥ 0.05), se aplicó la prueba t de Student para muestras pareadas con ajuste step-down de "
        "Holm-Bonferroni para controlar la tasa de error familiar (FWER; α = 0.05). Las variables dicotómicas pareadas bajo corte de red "
        "en B3 (I3 e I4_gpio) se analizaron mediante la prueba exacta de McNemar.",
    )

    # --- Section 5 (Fill empty 5.1 + past tense 5.2, 5.3, 5.4) ---
    p_51_head = find_para(doc, "5.1 Firmware embebido")
    set_para_text(
        p_51_head,
        "5.1 Firmware embebido y aplicación móvil de gemelo digital",
        size_pt=11.0,
        bold=True,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        keep_with_next=True,
    )
    # Find the empty body paragraph right after 5.1 heading
    paras_list = list(doc.paragraphs)
    idx_51 = [x._p for x in paras_list].index(p_51_head._p)
    p_51_body = paras_list[idx_51 + 1]
    set_para_text(
        p_51_body,
        "El firmware embebido se compiló en C++ sobre el framework Arduino y FreeRTOS mediante PlatformIO (placa esp32dev). "
        "Su diseño distribuyó la carga determinista en ambos núcleos del ESP32-WROOM-32: la tarea de adquisición y control en el "
        "Núcleo 1 (mep_sensor, prioridad 3, 10 Hz) leyó los canales GPIO34 y GPIO35, actualizó la máquina de estados finitos (FSM), "
        "evaluó localmente la lógica A2, registró las marcas esp_timer_get_time() en microsegundos y conmutó GPIO26, LEDs (GPIO25/23) "
        "y buzzer (GPIO19); simultáneamente, la tarea de comunicaciones en el Núcleo 0 (mep_comm, prioridad 1) administró la sesión "
        "Wi-Fi/MQTT hacia EMQX para publicar tramas JSON y recibir comandos en A1. Complementariamente, se implementó una aplicación "
        "web progresiva local (mobile_app/) en red LAN sobre HTTP y WebSockets MQTT para visualización de curvas en vivo, ajuste de "
        "escenarios de demostración y consulta auditable de resultados, manteniendo estrictamente separado el modo interactivo de "
        "supervisión respecto del cronometraje físico en microsegundos del nodo.",
    )

    p_52 = find_para(doc, "La infraestructura del host se ejecuta")
    set_para_text(
        p_52,
        "La infraestructura del host operó en Windows 11 sobre Docker Desktop y WSL2 mediante tres contenedores Linux aislados: "
        "EMQX 5.3.2 como broker MQTT (puerto 1884 hacia herramientas de auditoría del host y 18083 para tablero web), el proxy de "
        "deterioro de red en el puerto 1883 como puerta obligatoria de acceso del ESP32, y el servicio centralizado de decisión en "
        "Python encargado de suscribirse a la telemetría y despachar los comandos A1 hacia glp/esp32-01/command.",
    )
    p_53 = find_para(doc, "El contenedor proxy utiliza")
    set_para_text(
        p_53,
        "El contenedor proxy utilizó capacidades administrativas de red en Linux (NET_ADMIN) para aplicar degradación controlada "
        "sin alterar el código del broker. El régimen B2 inyectó retardo estocástico, jitter y descarte aleatorio de paquetes mediante "
        "tc netem, mientras que B3 pausó el contenedor mep_net_proxy para interrumpir el enlace TCP/MQTT conservando intacto el estado "
        "del broker EMQX.",
    )
    p_54 = find_para(doc, "El nodo experimental registra")
    set_para_text(
        p_54,
        "El nodo experimental registró en microsegundos la conmutación eléctrica real del pin de actuación GPIO26 (I4_gpio = 1 cuando "
        "alcanzó nivel HIGH de 3.3 V dentro de Tmax = 1000 ms). Aunque esto probó instrumentalmente que el microcontrolador ejecutó "
        "la orden de control eléctrico en el terminal físico, el banco mantuvo libre el pin GPIO32 destinado a un futuro sensor "
        "secundario de caudal o corriente eléctrica de extractor; en consecuencia, la métrica I4_physical_mitigation se declaró "
        "explícitamente como NA en todos los registros para preservar el rigor experimental.",
    )

    # --- Section 6 (All synced numbers + complete I1-I8 interpretation + B2 70% vs 10% note) ---
    p_61 = find_para(doc, "Previo a la ejecución de los bloques")
    set_para_text(
        p_61,
        f"Previo a la campaña factorial, se ejecutó la caracterización física del nodo esp32-01 (puerto serie COM5 a 115200 bps) "
        f"registrando {warmup_frames} tramas reales a 10 Hz en aire limpio ({w_bins} intervalos de 1 s en sensor_warmup.csv). La tasa de deriva |Δx/Δt|, "
        f"calculada mediante regresión lineal móvil OLS sobre ventanas de 25 s con promedios por segundo, convergió sostenidamente por debajo del criterio de "
        f"estabilidad (≤ 30 cuentas ADC/min), cerrando al final del calentamiento (t = {float(w_last['elapsed_s']):.2f} s) en "
        f"{float(w_last['mq2_drift_rate_adc_per_min']):.2f} cuentas ADC/min para MQ-2 y "
        f"{float(w_last['mq5_drift_rate_adc_per_min']):.2f} cuentas ADC/min para MQ-5 (indicador stabilized = 1 sostenido). "
        f"En la ventana estacionaria basal (baseline.csv, n = {baseline_n} muestras; Figura 2), el canal MQ-2 (GPIO34) promedió "
        f"{mq2_b_mean:.2f} ± {mq2_b_sd:.2f} cuentas ADC y el canal MQ-5 (GPIO35) promedió {mq5_b_mean:.2f} ± {mq5_b_sd:.2f} cuentas ADC, "
        f"registrándose cero falsas alarmas (I5 = 0) frente a los umbrales de WARNING (150 cuentas) y ALERT (400 cuentas). En la "
        f"verificación previa de red vía MQTT directo hacia el ESP32 (network_preflight.csv), B1 alcanzó 100.0 % de entrega (10/10 sondas, RTT = {b1_rtt:.2f} ms, "
        f"qdisc noqueue); B2 confirmó activa la regla tc netem (delay 200 ms, jitter 50 ms, pérdida nominal 10 %), elevando el RTT "
        f"medio a {b2_rtt:.2f} ms con {b2_deliv:.1f} % de entrega observada (7/10 sondas, {b2_loss:.1f} % pérdida muestral); y B3 "
        f"verificó 100.0 % de pérdida (0/5 sondas) al pausar mep_net_proxy. La diferencia observada en B2 respecto del 10 % nominal "
        f"obedeció a la variabilidad binomial esperada en una ráfaga diagnóstica corta de n = 10 paquetes (donde X ~ Binomial(10, 0.10) "
        f"presenta desvío estándar σ = 0.95 paquetes y P(X ≥ 3) = 7.02 %).",
    )

    p_62 = find_para(doc, "En el prepiloto físico (N = 6")
    set_para_text(
        p_62,
        f"En el prepiloto físico (N = 6 ejecuciones en 3 pares, prepilot_results.csv) y en la campaña experimental definitiva "
        f"(N = 36 ejecuciones individuales organizadas en 18 pares contrabalanceados, experimental_results.csv; Figura 3 y Figura 4), "
        f"todas las marcas temporales se capturaron en el reloj monotónico esp_timer_get_time(). En red normal B1, A1 completó el lazo "
        f"remoto real Wi-Fi/Proxy/EMQX en I1 = {i1_a1_b1:.2f} ± {i1_a1_b1_sd:.2f} ms (I2 = {i2_a1_b1:.2f} ± {i2_a1_b1_sd:.2f} ms), "
        f"mientras que A2 resolvió localmente en I1 = {i1_a2_b1:.2f} ± {i1_a2_b1_sd:.2f} ms (45.5 ± 0.5 µs; I2 = {i2_a2_b1:.2f} ± "
        f"{i2_a2_b1_sd:.2f} ms). Bajo red degradada B2, A1 incrementó su latencia de decisión {ratio_b2_b1:.1f}× hasta "
        f"I1 = {i1_a1_b2:.2f} ± {i1_a1_b2_sd:.2f} ms (I2 = {i2_a1_b2:.2f} ± {i2_a1_b2_sd:.2f} ms), en contraste con A2, que permaneció "
        f"invariable con I1 = {i1_a2_b2:.2f} ± {i1_a2_b2_sd:.2f} ms (45.5 ± 0.5 µs; I2 = {i2_a2_b2:.2f} ± {i2_a2_b2_sd:.2f} ms). Bajo corte total B3, "
        f"A1 excedió invariablemente la ventana límite (Tmax = 1000 ms), cayendo al 0 % de continuidad operativa (I3 = 0) y 0 % de "
        f"actuación en GPIO26 (I4_gpio = 0), mientras que A2 conservó 100 % de continuidad (I3 = 1) y actuación lógica (I4_gpio = 1) con "
        f"I1 = {i1_a2_b3:.2f} ± {i1_a2_b3_sd:.2f} ms (45.2 ± 0.4 µs) e I2 = {i2_a2_b3:.2f} ± {i2_a2_b3_sd:.2f} ms (Tabla 5).",
    )
    p_t5_cap = find_para(doc, "Tabla 5.")
    set_para_text(
        p_t5_cap,
        "Tabla 5. Resultados experimentales físicos en la matriz factorial 2 × 3 (Campaña definitiva, N = 36 ejecuciones individuales en 18 pares).",
        size_pt=9.5,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        keep_with_next=True,
    )
    p_t5_nota = find_para(doc, "Nota: Valores expresados")
    set_para_text(
        p_t5_nota,
        "Nota: Valores de I1 e I2 expresados como Media ± DE en milisegundos (n = 6 ejecuciones por celda, 18 pares totales). "
        "En A2_EDGE la latencia I1 medida en reloj esp_timer_get_time() fue de 45.2–45.5 µs (0.05 ± 0.00 ms redondeado a dos decimales). "
        "En las 36 ejecuciones físicas I4_physical_mitigation permaneció como NA al no instrumentarse sensor secundario en GPIO32.",
        size_pt=8.0,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
    )

    p_63 = find_para(doc, "La evaluación de normalidad mediante Shapiro-Wilk")
    set_para_text(
        p_63,
        f"La prueba de normalidad de Shapiro-Wilk sobre las diferencias pareadas (Δ_i = A1_i − A2_i) confirmó distribución normal "
        f"en los cuatro contrastes comparables de B1 y B2 (p entre {sh_p_min:.4f} y {sh_p_max:.4f}, todos p ≥ 0.05). La prueba t pareada con corrección Holm-Bonferroni "
        f"confirmó reducciones altamente significativas a favor de A2 en B1 para I1 ({i1_a1_b1:.2f} vs. {i1_a2_b1:.2f} ms; t = "
        f"{metrics['t_i1_b1']:.3f}, p_crudo = {metrics['p_raw_i1_b1']:.2e}, p_Holm = {metrics['p_holm_i1_b1']:.2e}) y para I2 "
        f"({i2_a1_b1:.2f} vs. {i2_a2_b1:.2f} ms; t = {metrics['t_i2_b1']:.3f}, p_Holm = {metrics['p_holm_i2_b1']:.2e}), así como en "
        f"B2 para I1 ({i1_a1_b2:.2f} vs. {i1_a2_b2:.2f} ms; t = {metrics['t_i1_b2']:.3f}, p_Holm = {metrics['p_holm_i1_b2']:.2e}) y "
        f"para I2 ({i2_a1_b2:.2f} vs. {i2_a2_b2:.2f} ms; t = {metrics['t_i2_b2']:.3f}, p_Holm = {metrics['p_holm_i2_b2']:.2e}). En el "
        f"régimen de corte total B3, la prueba exacta de McNemar sobre los 6 pares discordantes (b = 6 con A2 = 1 y A1 = 0; c = 0) "
        f"evidenció ventaja significativa en continuidad I3 y mitigación lógica I4_gpio (p = 0.03125 < 0.05).",
    )

    p_64 = find_para(doc, "Adicionalmente a la matriz principal")
    set_para_text(
        p_64,
        f"Respecto de la interpretación integral de los indicadores I1–I8: mientras I1 e I2 reflejaron la independencia temporal de A2 "
        f"frente al transporte MQTT (~0.045 ms de decisión local y {i2_a2_min:.2f}–{i2_a2_max:.2f} ms de respuesta total desde el estímulo "
        f"incluyendo la ventana de muestreo ADC de 10 Hz) e I3/I4_gpio demostraron la continuidad ininterrumpida del pin de mitigación GPIO26 "
        f"(con I4_physical = NA acotado por diseño), los indicadores I5–I8 validaron la estabilidad y ciberseguridad operacional del "
        f"nodo físico (robustness_tests.csv). El indicador I5 corroboró cero disparos espurios en las {baseline_n} muestras basales en aire "
        f"limpio. El indicador I6 alcanzó el 100 % (I6 = 1) al rechazar payloads JSON malformados (escenario S6a, código MALFORMED_JSON) "
        f"y estados destino inválidos en A1 (S6b, INVALID_TARGET_STATE) sin degradar la FSM. El indicador I7 verificó el rechazo seguro (I7 = 1, "
        f"razón ACTIVE_ALERT) al bloquear órdenes remotas destinadas a forzar estado NORMAL durante una alerta activa en A2 (S7). "
        f"Finalmente, el indicador I8 midió un tiempo de recuperación de telemetría MQTT hacia EMQX de {i8_mean:.2f} ± {i8_sd:.2f} ms (rango de "
        f"{i8_min:.2f} ms a {i8_max:.2f} ms) tras la transición B3 → B1 al reanudar mep_net_proxy, sin pérdida del estado protector local.",
    )

    p_65 = find_para(doc, "La totalidad de la campaña física superó")
    set_para_text(
        p_65,
        "La totalidad de la campaña cumplió las auditorías automatizadas de prontitud metodológica y las pruebas unitarias e "
        "integración en Python. Cada una de las 42 ejecuciones experimentales (N = 6 de prepiloto en 3 pares y N = 36 definitivas en 18 pares) "
        "quedó respaldada en su carpeta individual trials/<trial_id>/ con la traza serial completa del ESP32, eventos JSONL concordantes con "
        "el registro TRIAL_SUMMARY en microsegundos, estado de contenedores Docker/tc netem, registro validado de 53 columnas (trial.csv) y "
        "gráfica temporal individual, complementado con el registro de encaminamiento centralizado A1 en mqtt_a1_command_trace.jsonl.",
    )

    # --- Update all 5 Tables (Obs 6) ---
    t0, t1, t2, t3, t4 = doc.tables

    # Table 1 (A1 vs A2)
    t0.rows[0].cells[0].text = "Dimensión"
    t0.rows[0].cells[1].text = "A1: Centralizada (Broker MQTT)"
    t0.rows[0].cells[2].text = "A2: Edge-autónoma (MCU local)"
    t0.rows[4].cells[1].text = (
        f"18 pares (N = 36): I1 = {i1_a1_b1:.2f} ms (B1), {i1_a1_b2:.2f} ms (B2), Timeout / 0 % continuidad (B3)"
    )
    t0.rows[4].cells[2].text = (
        f"18 pares (N = 36): I1 = {i1_a2_b1:.2f} ms (B1), {i1_a2_b2:.2f} ms (B2), {i1_a2_b3:.2f} ms y 100 % continuidad (B3)"
    )
    style_jart_table(t0, [1.30, 2.85, 2.85])

    # Table 2 (Pinout)
    t1.rows[0].cells[0].text = "Señal / Sensor"
    t1.rows[0].cells[1].text = "Pin GPIO"
    t1.rows[0].cells[2].text = "Tipo eléctrico y propósito experimental"
    t1.rows[1].cells[2].text = "Entrada analógica ADC1_CH6 vía divisor 10 kΩ/20 kΩ (0–4095 cuentas ADC)"
    t1.rows[2].cells[2].text = "Entrada analógica ADC1_CH7 vía divisor 10 kΩ/20 kΩ (0–4095 cuentas ADC)"
    style_jart_table(t1, [1.75, 0.95, 4.30], center_cols={1})

    # Table 3 (2x3 Matrix)
    t2.rows[0].cells[0].text = "Factor Arquitectura (A)"
    t2.rows[0].cells[1].text = "B1: Normal (0 ms, 0 %)"
    t2.rows[0].cells[2].text = "B2: Degradada (200 ms, 50 ms jitter, 10 %)"
    t2.rows[0].cells[3].text = "B3: Interrumpida (100 % corte)"
    style_jart_table(t2, [1.90, 1.55, 2.00, 1.55], center_cols={1, 2, 3})

    # Table 4 (I1..I8)
    t3.rows[0].cells[0].text = "ID"
    t3.rows[0].cells[1].text = "Indicador (Unidad)"
    t3.rows[0].cells[2].text = "Definición matemática / Significado operacional"
    ind_updates = [
        ("I1", "Latencia de decisión (ms)", "I1 = (t_decision − t_threshold) / 1000; desde cruce Δ hasta decisión lógica disponible."),
        ("I2", "Tiempo de respuesta (ms)", "I2 = (t_actuation_gpio − t_stimulus) / 1000; desde estímulo hasta conmutación GPIO26."),
        ("I3", "Continuidad operativa (% / bin.)", "Fracción de ensayos completados dentro de Tmax = 1000 ms (I3 ∈ {0, 1})."),
        ("I4", "Mitigación lógica / física", "Conmutación GPIO26 = HIGH en microsegundos (I4_gpio ∈ {0, 1}); confirmación mecánica I4_physical = NA."),
        ("I5", "Tasa de falsas alarmas", "Eventos WARNING/ALERT espurios durante ventana de línea base en aire limpio (I5 = 0)."),
        ("I6", "Tolerancia a fallos (I6)", "Rechazo determinista de JSON malformado o estado objetivo inválido (ACK REJECTED)."),
        ("I7", "Seguridad ante comandos (I7)", "Bloqueo de anulación remota a NORMAL mientras persiste alerta activa (ACTIVE_ALERT)."),
        ("I8", "Tiempo de recuperación (ms)", "I8 = (t_telemetría_válida − t_broker_disponible) / 10^6 tras restablecer enlace B3 → B1."),
    ]
    for r_i, (iid, name_u, desc) in enumerate(ind_updates, start=1):
        t3.rows[r_i].cells[0].text = iid
        t3.rows[r_i].cells[1].text = name_u
        t3.rows[r_i].cells[2].text = desc
    style_jart_table(t3, [0.55, 1.85, 4.60], center_cols={0})

    # Table 5 (Empirical Results Matrix)
    t4.rows[0].cells[0].text = "Condición (n=6 c/u)"
    t4.rows[0].cells[1].text = "I1 Decisión (ms)"
    t4.rows[0].cells[2].text = "I2 Respuesta (ms)"
    t4.rows[0].cells[3].text = "I3 Continuidad"
    t4.rows[0].cells[4].text = "I4_gpio (GPIO26)"
    t5_rows_data = [
        ("A1B1 (Central / Normal)", f"{i1_a1_b1:.2f} ± {i1_a1_b1_sd:.2f}", f"{i2_a1_b1:.2f} ± {i2_a1_b1_sd:.2f}", "100 % (6/6)", "100 % (6/6)"),
        ("A1B2 (Central / Degrad.)", f"{i1_a1_b2:.2f} ± {i1_a1_b2_sd:.2f}", f"{i2_a1_b2:.2f} ± {i2_a1_b2_sd:.2f}", "100 % (6/6)", "100 % (6/6)"),
        ("A1B3 (Central / Corte)", "Timeout (>1000)", "Timeout (>1000)", "0 % (0/6)", "0 % (0/6)"),
        ("A2B1 (Edge / Normal)", f"{i1_a2_b1:.2f} ± {i1_a2_b1_sd:.2f}", f"{i2_a2_b1:.2f} ± {i2_a2_b1_sd:.2f}", "100 % (6/6)", "100 % (6/6)"),
        ("A2B2 (Edge / Degrad.)", f"{i1_a2_b2:.2f} ± {i1_a2_b2_sd:.2f}", f"{i2_a2_b2:.2f} ± {i2_a2_b2_sd:.2f}", "100 % (6/6)", "100 % (6/6)"),
        ("A2B3 (Edge / Corte)", f"{i1_a2_b3:.2f} ± {i1_a2_b3_sd:.2f}", f"{i2_a2_b3:.2f} ± {i2_a2_b3_sd:.2f}", "100 % (6/6)", "100 % (6/6)"),
    ]
    for r_i, vals in enumerate(t5_rows_data, start=1):
        for c_i, val in enumerate(vals):
            t4.rows[r_i].cells[c_i].text = val
    style_jart_table(t4, [1.85, 1.40, 1.40, 1.15, 1.20], center_cols={1, 2, 3, 4})

    # --- Embed Publication Figures (Obs 6) ---
    # Embed Figure 1 inside 1-col block of 3.1 (before empty sectBreak paragraph right after Tabla 1)
    paras_ref = list(doc.paragraphs)
    idx_t1_cap = [x._p for x in paras_ref].index(p_t1_cap._p)
    anchor_fig1 = paras_ref[idx_t1_cap + 1]  # empty paragraph ending 1-col section
    insert_figure_before(
        anchor_fig1,
        FIG_DIR / "Figure_1_System_Architecture.png",
        "Figura 1. Arquitectura comparativa del prototipo IoT para mitigación de fugas de GLP: ruta centralizada vía proxy/EMQX (A1) frente a lazo autónomo local en el borde (A2).",
        width_in=6.20,
    )

    # Embed Figure 2 (Warmup & baseline OLS) before Section 6.2
    anchor_62 = find_para(doc, "6.2 Desempeño en el prepiloto")
    insert_figure_before(
        anchor_62,
        FIG_DIR / "Figure_6_Sensor_Warmup_Characterization.png",
        f"Figura 2. Curva física de estabilización térmica y tasa de deriva OLS de los sensores MQ-2 y MQ-5 en aire limpio ({warmup_frames} tramas a 10 Hz; criterio ≤ 30 cuentas ADC/min).",
        width_in=3.28,
    )

    # Embed Figures 3 & 4 inside 1-col block right before empty paragraph / 6.3
    anchor_63 = find_para(doc, "6.3 Análisis estadístico inferencial")
    insert_figure_before(
        anchor_63,
        FIG_DIR / "Figure_7_Decision_Latency_Comparison.png",
        "Figura 3. Comparación de la latencia de decisión (I1) entre arquitecturas A1 y A2 a través de los regímenes B1, B2 y B3 (N = 36 ejecuciones en 18 pares).",
        width_in=3.28,
    )
    insert_figure_before(
        anchor_63,
        FIG_DIR / "Figure_9_Operational_Continuity.png",
        "Figura 4. Continuidad operativa del lazo crítico (I3) y conmutación lógica de mitigación en GPIO26 (I4_gpio) frente a degradación y corte total de red.",
        width_in=3.28,
    )

    # --- Insert Section 7. Discusión & Rewrite Section 8. Conclusiones (Obs 9 & 10) ---
    p_old_conc_h = find_para(doc, "7. Conclusiones")
    # Insert 7. Discusión right before old 7. Conclusiones (preserving References right after)
    insert_styled_para_before(
        p_old_conc_h,
        "7. Discusión",
        size_pt=11.0,
        bold=True,
        italic=False,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        keep_with_next=True,
        space_before=8.0,
        space_after=4.0,
    )
    insert_styled_para_before(
        p_old_conc_h,
        f"Los resultados experimentales obtenidos confirmaron la hipótesis central de diseño arquitectónico y dialogaron "
        f"directamente con la literatura previa del área. En primer lugar, respecto de la instrumentación química de bajo costo, "
        f"Bueno Vera et al. (2022), Mashuri et al. (2025) y Flores Pacheco y Wesember Gomez (2024) demostraron la factibilidad de "
        f"monitorear fugas de GLP mediante sensores de la familia MQ; sin embargo, dichos enfoques privilegiaron el monitoreo "
        f"conectado sin someter a ensayo factorial la caída o congestión del canal. Al mantener constantes las condiciones de entrada "
        f"mediante estímulo electrónico controlado tras verificar la línea base física en aire limpio (MQ-2 = {mq2_b_mean:.2f} ADC; "
        f"MQ-5 = {mq5_b_mean:.2f} ADC), el presente estudio demostró que el cuello de botella temporal no reside en el tiempo de "
        f"muestreo o procesamiento local del microcontrolador, sino en el acoplamiento hacia la red.",
        size_pt=11.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=4.0,
    )
    insert_styled_para_before(
        p_old_conc_h,
        f"En segundo lugar, frente a propuestas basadas en aprendizaje profundo multivariado ejecutado en infraestructura remota "
        f"como el enfoque NDAMA de Dashdondov et al. (2023), la regla diferencial acotada en el borde (A2) demostró que una máquina de "
        f"estados finitos sobre un ESP32-WROOM-32 resuelve la clasificación y actuación lógica en apenas {i1_a2_b1:.2f}–{i1_a2_b2:.2f} ms (~45.5 µs), "
        f"con una huella determinista de memoria que coexistió con la publicación asíncrona de telemetría. De manera concordante con "
        f"Mishra y Kertész (2020) y Kashyap et al. (2024), el broker EMQX ofreció baja sobrecarga bajo condiciones nominales B1 "
        f"(I1 = {i1_a1_b1:.2f} ms); sin embargo, incluso un broker robusto resulta incapaz de garantizar tiempos de respuesta acotados "
        f"cuando el canal físico sufre jitter o pérdidas como en B2 (elevando I1 a {i1_a1_b2:.2f} ms, incremento de {ratio_b2_b1:.1f}×) o "
        f"colapsa por completo en B3 (0 % de continuidad en A1).",
        size_pt=11.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=4.0,
    )
    insert_styled_para_before(
        p_old_conc_h,
        f"Finalmente, la conservación íntegra de la continuidad operativa de A2 en B3 (100 %, p = 0.03125 en prueba exacta de McNemar) "
        f"materializó empíricamente los principios teóricos de computación en el borde planteados por Shi et al. (2016) y "
        f"Satyanarayanan (2017): desplazar la decisión crítica de seguridad al extremo físico reduce la vulnerabilidad ante cortes "
        f"de enlace, preservando a MQTT exclusivamente para observabilidad y supervisión remota. Asimismo, en coherencia con Morabito "
        f"(2017), la contenerización con Docker y tc netem en el host demostró ser un mecanismo altamente reproducible para emular "
        f"deterioro de red sin comprometer el realismo del hardware embebido ni la trazabilidad de la campaña.",
        size_pt=11.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=6.0,
    )

    # Renumber Conclusions to Section 8 aligned 1-to-1 with O1..O6
    set_para_text(
        p_old_conc_h,
        "8. Conclusiones, limitaciones metodológicas y trabajo futuro",
        size_pt=11.0,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        keep_with_next=True,
        space_before=6.0,
        space_after=4.0,
    )
    p_c1 = find_para(doc, "Los resultados experimentales sobre el prototipo")
    set_para_text(
        p_c1,
        f"En correspondencia directa con los seis objetivos específicos planteados en la Sección 1.1, la evidencia experimental "
        f"permitió concluir lo siguiente: (O1) el nodo físico ESP32-WROOM-32 con divisores resistivos 10 kΩ/20 kΩ alcanzó estabilidad "
        f"térmica sostenida (|Δx/Δt| ≤ 30 cuentas ADC/min por regresión OLS) con línea base limpia de MQ-2 = {mq2_b_mean:.2f} ± "
        f"{mq2_b_sd:.2f} y MQ-5 = {mq5_b_mean:.2f} ± {mq5_b_sd:.2f} cuentas ADC y cero falsas alarmas (I5 = 0); (O2) la arquitectura "
        f"contenerizada basada en EMQX 5.3.2 y proxy tc netem reprodujo de forma determinista y auditable los regímenes B1, B2 y B3; "
        f"(O3) la arquitectura edge-autónoma A2 redujo la latencia de decisión I1 de {i1_a1_b1:.2f} ms a {i1_a2_b1:.2f} ms en B1 y de "
        f"{i1_a1_b2:.2f} ms a {i1_a2_b2:.2f} ms bajo degradación B2, conservando tiempos totales de respuesta I2 entre {i2_a2_min:.2f} ms y {i2_a2_max:.2f} ms; "
        f"(O4) ante interrupción total del enlace en B3, A2 preservó 100 % de continuidad (I3) y actuación lógica en GPIO26 (I4_gpio), "
        f"frente al colapso total (0 %) de la arquitectura centralizada A1; (O5) el firmware rechazó el 100 % de payloads corruptos y "
        f"órdenes remotas inseguras (I6 = 1, I7 = 1), restableciendo la telemetría hacia EMQX tras reconexión en un rango de {i8_min:.2f} a "
        f"{i8_max:.2f} ms (I8); y (O6) las pruebas t pareadas con corrección Holm-Bonferroni (p_Holm ≤ {max(metrics['p_holm_i1_b1'], metrics['p_holm_i2_b1'], metrics['p_holm_i1_b2'], metrics['p_holm_i2_b2']):.4f}) y la prueba exacta "
        f"de McNemar (p = 0.03125) confirmaron la significancia estadística de todas las mejoras reportadas.",
    )
    p_c2 = find_para(doc, "Como primera limitación metodológica")
    set_para_text(
        p_c2,
        "Como primera limitación metodológica declarada con rigor, los sensores MQ-2 y MQ-5 se reportaron en cuentas crudas del ADC "
        "de 12 bits (0–4095) y excursiones diferenciales Δ = x − b respecto de la línea base en aire limpio, y la campaña temporal "
        "empleó estímulo electrónico controlado (Δ ≥ 400 cuentas ADC) en lugar de exposición química a concentraciones certificadas "
        "de propano/butano en ppm o %LEL. Como segunda limitación, se instrumentó en microsegundos la conmutación eléctrica del pin "
        "de salida GPIO26 (I4_gpio = 1), pero el prototipo aún no incorporó el transductor físico secundario en GPIO32 (sensor de "
        "corriente o flujo de aire de extracción), manteniendo explícitamente I4_physical_mitigation = NA.",
    )
    p_c3 = find_para(doc, "Como trabajo futuro para la extensión")
    set_para_text(
        p_c3,
        "Como trabajo futuro para el escalamiento industrial del sistema se proyectó: (i) acoplar la etapa de potencia con extractor "
        "y electroválvula junto con el sensor de realimentación en GPIO32 para validar I4_physical_mitigation; (ii) realizar curvas "
        "de calibración frente a mezclas patrón de propano/butano en cámara controlada de ensayo; y (iii) extender la plataforma hacia "
        "una red multinodo en cocinas comerciales coordinada mediante EMQX preservando la autonomía local de cada nodo en el borde.",
    )

    DOCX_REPO.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(DOCX_REPO))
    export_pdf_via_word_com(DOCX_REPO, PDF_REPO)

    for dst in (DOCX_SENSOR, DOCX_DOWNLOADS):
        shutil.copy2(DOCX_REPO, dst)
    for dst in (PDF_SENSOR, PDF_DOWNLOADS):
        shutil.copy2(PDF_REPO, dst)

    print(f"[+] Updated {DOCX_REPO} ({DOCX_REPO.stat().st_size:,} bytes)")
    print(f"[+] Exported {PDF_REPO} ({PDF_REPO.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
