"""Generator of the comprehensive Word document for paper deliverables and pre-pilot milestone.

Produces:
- C:/Users/villa/Downloads/MEP_GLPIoT_Avance_Entregables_Paper.docx
- docs/MEP_GLPIoT_Avance_Entregables_Paper.docx
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil

import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DOCX_PROJECT = PROJECT_ROOT / "docs" / "MEP_GLPIoT_Avance_Entregables_Paper.docx"
OUTPUT_DOCX_DOWNLOADS = Path(r"C:\Users\villa\Downloads\MEP_GLPIoT_Avance_Entregables_Paper.docx")

# Assets
FIG1_PATH = PROJECT_ROOT / "paper_artifacts" / "figures" / "Figure_1_System_Architecture.png"
FIG6_PATH = PROJECT_ROOT / "paper_artifacts" / "figures" / "Figure_6_Sensor_Warmup_Characterization.png"
FIG7_PATH = PROJECT_ROOT / "paper_artifacts" / "figures" / "Figure_7_Decision_Latency_Comparison.png"
FIG9_PATH = PROJECT_ROOT / "paper_artifacts" / "figures" / "Figure_9_Operational_Continuity.png"
SIM_A1B1_SCREENSHOT = PROJECT_ROOT / "evidence" / "02_simulation" / "A1_B1" / "screenshot.png"
SIM_A2B3_SCREENSHOT = PROJECT_ROOT / "evidence" / "02_simulation" / "A2_B3" / "screenshot.png"

# Color Palette
COLOR_PRIMARY_HEX = "1E3A8A"       # Navy Blue
COLOR_SECONDARY_HEX = "0D9488"     # Teal
COLOR_DARK_HEX = "0F172A"          # Slate 900
COLOR_MUTED_HEX = "475569"         # Slate 600
COLOR_BG_LIGHT_HEX = "F8FAFC"      # Slate 50
COLOR_CALLOUT_BG_HEX = "EFF6FF"    # Light Blue 50
COLOR_CALLOUT_BORDER = "2563EB"    # Blue 600
COLOR_SUCCESS_HEX = "15803D"       # Green 700
COLOR_ALERT_HEX = "B91C1C"         # Red 700

PRIMARY_RGB = RGBColor(30, 58, 138)
SECONDARY_RGB = RGBColor(13, 148, 136)
DARK_RGB = RGBColor(15, 23, 42)
MUTED_RGB = RGBColor(71, 85, 105)


def set_cell_shading(cell, color_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith("shd"):
            tcPr.remove(child)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=120, bottom=120, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)


def style_table(table, col_widths: list[float], header_bg=COLOR_PRIMARY_HEX):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    num_cols = len(col_widths)

    # Header Row
    header_tr = table.rows[0]
    trPr = header_tr._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

    for idx, cell in enumerate(header_tr.cells):
        set_cell_shading(cell, header_bg)
        set_cell_margins(cell, top=140, bottom=140, left=160, right=160)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.bold = True
            r.font.color.rgb = RGBColor(255, 255, 255)
            r.font.size = Pt(8.5)

    # Body Rows
    for r_idx, row in enumerate(table.rows[1:], start=1):
        bg = COLOR_BG_LIGHT_HEX if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, cell in enumerate(row.cells):
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            for run in p.runs:
                run.font.size = Pt(8.5)
                run.font.color.rgb = DARK_RGB

    # Set Widths
    for row in table.rows:
        for idx, width in enumerate(col_widths):
            row.cells[idx].width = Inches(width)


def add_callout(doc, text: str, title: str = "NOTA METODOLÓGICA", border_color=COLOR_CALLOUT_BORDER, bg_color=COLOR_CALLOUT_BG_HEX):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.5)
    set_cell_shading(cell, bg_color)
    set_cell_margins(cell, top=140, bottom=140, left=200, right=180)

    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="36" w:space="0" w:color="{border_color}"/>'
        f'<w:top w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    run_t = p.add_run(f"[{title}] ")
    run_t.font.bold = True
    run_t.font.size = Pt(8.5)
    run_t.font.color.rgb = PRIMARY_RGB

    run_b = p.add_run(text)
    run_b.font.size = Pt(8.5)
    run_b.font.color.rgb = DARK_RGB

    # Spacer after table
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_figure_with_caption(doc, img_path: Path, caption: str, width_in=5.8):
    if not img_path.exists():
        p = doc.add_paragraph(f"[Figura no encontrada en ruta: {img_path}]")
        p.runs[0].font.italic = True
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(4)
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(10)
    run_cap = p_cap.add_run(caption)
    run_cap.font.bold = True
    run_cap.font.size = Pt(8.5)
    run_cap.font.color.rgb = MUTED_RGB


def add_heading_1(doc, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(13.5)
    r.font.bold = True
    r.font.color.rgb = PRIMARY_RGB
    return p


def add_heading_2(doc, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = SECONDARY_RGB
    return p


def add_heading_3(doc, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = DARK_RGB
    return p


def add_body_p(doc, text: str, space_after=4):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.color.rgb = DARK_RGB
    return p


def build_deliverables_document():
    print("[*] Starting Word Document generation for Deliverables Milestone...")
    doc = docx.Document()

    # Configure Margins: 1 inch (72 pt / 1440 dxa)
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.different_first_page_header_footer = True

        # Header (Pages 2+)
        hdr = section.header
        p_hdr = hdr.paragraphs[0]
        p_hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r_hdr = p_hdr.add_run("MEP GLP-IoT | Informe Consolidado de Avance de Entregables (Fase Software y Simulación)")
        r_hdr.font.size = Pt(7.5)
        r_hdr.font.color.rgb = MUTED_RGB

        # Footer
        ftr = section.footer
        p_ftr = ftr.paragraphs[0]
        p_ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_ftr = p_ftr.add_run("Universidad Nacional de Trujillo — Ingeniería de Sistemas — Periodo 2026-II")
        r_ftr.font.size = Pt(7.5)
        r_ftr.font.color.rgb = MUTED_RGB

    # =========================================================================
    # PORTADA / ENCABEZADO FORMAL
    # =========================================================================
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_before = Pt(10)
    p_inst.paragraph_format.space_after = Pt(2)
    r_inst = p_inst.add_run("UNIVERSIDAD NACIONAL DE TRUJILLO\nFACULTAD DE INGENIERÍA — ESCUELA DE INGENIERÍA DE SISTEMAS")
    r_inst.font.name = "Calibri"
    r_inst.font.size = Pt(11)
    r_inst.font.bold = True
    r_inst.font.color.rgb = PRIMARY_RGB

    p_doc_type = doc.add_paragraph()
    p_doc_type.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_doc_type.paragraph_format.space_before = Pt(12)
    p_doc_type.paragraph_format.space_after = Pt(4)
    r_type = p_doc_type.add_run("INFORME DE AVANCE Y CONGELAMIENTO DE ENTREGABLES DEL PAPER\nFASE SOFTWARE, SIMULACIÓN FACTORIAL E INSTRUMENTACIÓN EXPERIMENTAL")
    r_type.font.name = "Calibri"
    r_type.font.size = Pt(14)
    r_type.font.bold = True
    r_type.font.color.rgb = DARK_RGB

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(4)
    p_sub.paragraph_format.space_after = Pt(16)
    r_sub = p_sub.add_run(
        "Proyecto de Investigación:\n"
        "«Arquitectura IoT edge-autónoma basada en MQTT y virtualización con Docker\n"
        "para detección y mitigación de fugas de GLP»"
    )
    r_sub.font.name = "Calibri"
    r_sub.font.size = Pt(10.5)
    r_sub.font.italic = True
    r_sub.font.color.rgb = SECONDARY_RGB

    # Metadata Table
    meta_tbl = doc.add_table(rows=5, cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_data = [
        ("Docente Revisor / Asesor:", "Ing. José Gómez Avila"),
        ("Asignatura / Contexto Académico:", "Formulación y Ejecución de Tesis / Paper Científico JART (2026-II)"),
        ("Fecha de Cierre y Emisión:", "18 de octubre de 2026"),
        ("Versión del Entregable:", "Versión 1.0 — Oficial para Handoff a Fase Física"),
        ("Estado de la Plataforma:", "Infraestructura Docker activa, 148 tests pasados, simulación 2x3 completada"),
    ]
    for i, (k, v) in enumerate(meta_data):
        row = meta_tbl.rows[i]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width, c1.width = Inches(2.2), Inches(4.3)
        c0.paragraphs[0].text = k
        c0.paragraphs[0].runs[0].font.bold = True
        c0.paragraphs[0].runs[0].font.size = Pt(8.5)
        c0.paragraphs[0].runs[0].font.color.rgb = PRIMARY_RGB
        c1.paragraphs[0].text = v
        c1.paragraphs[0].runs[0].font.size = Pt(8.5)
        set_cell_shading(c0, COLOR_BG_LIGHT_HEX)
        set_cell_shading(c1, "FFFFFF")
        set_cell_margins(c0, 60, 60, 100, 100)
        set_cell_margins(c1, 60, 60, 100, 100)

    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    add_callout(
        doc,
        "El presente informe consolida formalmente todos los entregables desarrollados y validados durante la fase de preparación "
        "software, simulación e instrumentación experimental (Entregables 1 al 17). Los componentes computacionales, los "
        "esquemas de datos de 53 columnas, el protocolo de balanceo de ensayos, las pruebas de software (148 tests pasados) y el "
        "pipeline de inferencia estadística quedan oficialmente congelados, estableciendo una plataforma rigurosa para la integración física inmediata del hardware.",
        title="DECLARACIÓN DE INTEGRIDAD Y CONGELAMIENTO METODOLÓGICO"
    )

    # =========================================================================
    # SECCIÓN I: MATRIZ Y TABLERO DE ESTADO DE LOS 17 ENTREGABLES
    # =========================================================================
    add_heading_1(doc, "I. Tablero General de Estado de los 17 Entregables")
    add_body_p(
        doc,
        "Para garantizar que cada actividad técnica ejecutada produzca evidencia reproducible y utilizable directamente en el paper "
        "científico, se definió un plan secuencial de 17 entregables normativos. La siguiente matriz resume el estado exacto de cada uno "
        "al cierre de la presente fase:"
    )

    deliv_tbl = doc.add_table(rows=18, cols=4)
    deliv_widths = [0.8, 2.5, 1.4, 1.8]
    deliv_data = [
        ("N°", "Entregable Normativo", "Estado Actual", "Evidencia Principal Archivada"),
        ("E01", "Plataforma software e infraestructura Docker", "COMPLETADO", "evidence/01_infrastructure/ (docker_ps, ports)"),
        ("E02", "Simulación funcional A1/A2 x B1/B2/B3", "COMPLETADO", "evidence/02_simulation/ (6 celdas, trial, events, trace)"),
        ("E03", "Esquema estándar de datos (53 columnas)", "COMPLETADO", "docs/EXPERIMENTAL_DATA_SCHEMA.md"),
        ("E04", "Sistema de identificación y balanceo de trials", "COMPLETADO", "docs/TRIAL_IDENTIFICATION_SYSTEM.md"),
        ("E05", "Recuperación y preflight del prototipo físico", "PREPARADO", "docs/EXPERIMENTAL_CHECKLIST.md (Puntos 1-3)"),
        ("E06", "Caracterización del warm-up MQ-2 y MQ-5", "PREPARADO", "docs/PREPILOT_PROTOCOL.md + Fig. 6"),
        ("E07", "Definición del baseline dinámico y variabilidad", "PREPARADO", "docs/PREPILOT_PROTOCOL.md (Fórmula y umbrales)"),
        ("E08", "Verificación basal de falsas alarmas (I5)", "PREPARADO", "docs/PREPILOT_PROTOCOL.md (Tasa y ventana)"),
        ("E09", "Protocolo del prepiloto físico pareado", "PREPARADO", "docs/PREPILOT_PROTOCOL.md (8-10 pares balanceados)"),
        ("E10", "Selección científica de condición B2", "METODOLOGÍA LISTA", "Criterio B1 < B2 < B3 post-prepiloto"),
        ("E11", "Experimento principal factorial 2x3", "SCHEDULE GENERADO", "config/trial_schedule_experiment.csv (180 tr.)"),
        ("E12", "Indicadores formales de desempeño (I1 a I8)", "COMPLETADO", "paper_artifacts/tables/Table_III_*.tex"),
        ("E13", "Pruebas de fallos satélite (S0, S5, S6, S7)", "PREPARADO", "docs/EXPERIMENTAL_DATA_SCHEMA.md"),
        ("E14", "Pipeline de análisis estadístico e inferencia", "COMPLETADO", "scripts/analyze_results.py + STATISTICAL_*.md"),
        ("E15", "Figuras normativas para el manuscrito", "COMPLETADO", "paper_artifacts/figures/ (Fig 1, 6, 7, 9)"),
        ("E16", "Tablas normativas IEEE para el paper", "COMPLETADO", "paper_artifacts/tables/ (Tables I, II, III, IV)"),
        ("E17", "Actualización del manuscrito y handoff", "COMPLETADO", "Paper_JART_2do_Avance_GLPIoT.docx (Sec. VI)"),
    ]
    for r_idx, row in enumerate(deliv_tbl.rows):
        for c_idx, val in enumerate(deliv_data[r_idx]):
            row.cells[c_idx].paragraphs[0].text = val
    style_table(deliv_tbl, deliv_widths)

    add_body_p(doc, "")

    # =========================================================================
    # SECCIÓN II: ARQUITECTURA SOFTWARE E INFRAESTRUCTURA DOCKER
    # =========================================================================
    add_heading_1(doc, "II. Entregable 1: Arquitectura Software e Infraestructura Virtualizada")
    add_body_p(
        doc,
        "La arquitectura del sistema fue concebida para resolver la premisa de seguridad crítica: «La mitigación activa de una fuga de gas "
        "no debe depender de la disponibilidad del enlace de red ni del tiempo de ida y vuelta hacia un servidor central». "
        "Para posibilitar la contrastación empírica rigurosa, se implementaron dos topologías arquitectónicas evaluadas en paralelo:"
    )

    add_heading_2(doc, "1. Comparativa Estructural entre Arquitecturas A1 y A2")
    arch_tbl = doc.add_table(rows=5, cols=3)
    arch_widths = [1.8, 2.3, 2.4]
    arch_rows = [
        ("Dimensión Operativa", "Arquitectura Centralizada (A1)", "Arquitectura Edge-Autónoma (A2 - Propuesta)"),
        ("Ruta Crítica de Decisión", "Sensor -> ESP32 -> WiFi -> Proxy -> Broker EMQX -> Decision Service -> Broker -> Proxy -> ESP32 -> GPIO26", "Sensor -> ADC FreeRTOS -> Regla Local (delta >= 400) -> GPIO26"),
        ("Rol del Protocolo MQTT", "Sincrónico y esencial dentro del lazo cerrado de control. La desconexión interrumpe la mitigación.", "Asíncrono y desacoplado para telemetría, auditoría forense, supervisión y control de configuración."),
        ("Comportamiento ante Falla B3", "El bucle colapsa por timeout; la orden SET_STATE no arriba al microcontrolador.", "El bucle crítico local opera en < 1 ms; el actuador mitiga inmediatamente sin conexión."),
        ("Identidad y Espacio MQTT", "device_id = esp32-01 | Tópicos glp/esp32-01/telemetry y glp/esp32-01/command", "device_id = esp32-01 | Tópicos glp/esp32-01/telemetry (QoS 0/1)"),
    ]
    for r_idx, row in enumerate(arch_tbl.rows):
        for c_idx, val in enumerate(arch_rows[r_idx]):
            row.cells[c_idx].paragraphs[0].text = val
    style_table(arch_tbl, arch_widths)

    add_body_p(doc, "")
    add_figure_with_caption(
        doc,
        FIG1_PATH,
        "Figura 1. Arquitectura integral del sistema experimental MEP GLP-IoT y plataforma de virtualización con Docker."
    )

    add_heading_2(doc, "2. Verificación de la Infraestructura Docker y Conectividad")
    add_body_p(
        doc,
        "La infraestructura de soporte experimental se ejecuta en contenedores Linux Docker Desktop bajo una red puente interna (glp_net). "
        "Se verificó la salud operativa de cada contenedor y la accesibilidad de los puertos de comunicación requeridos:"
    )

    dock_tbl = doc.add_table(rows=4, cols=5)
    dock_widths = [1.3, 1.4, 1.1, 1.4, 1.3]
    dock_rows = [
        ("Contenedor", "Imagen Base", "Estado", "Mapeo de Puertos", "Función Experimental"),
        ("mep_emqx", "emqx/emqx:5.3.2", "Up (healthy)", "1884->1883, 18083->18083", "Broker MQTT v5.0 cluster"),
        ("mep_net_proxy", "docker-network-impairment-proxy", "Up", "1883->1883 (TCP)", "Proxy socat con tc netem (NET_ADMIN)"),
        ("mep_decision_service", "docker-decision-service", "Up", "Red interna glp_net", "Motor de decisión centralizado A1"),
    ]
    for r_idx, row in enumerate(dock_tbl.rows):
        for c_idx, val in enumerate(dock_rows[r_idx]):
            row.cells[c_idx].paragraphs[0].text = val
    style_table(dock_tbl, dock_widths)

    add_body_p(doc, "")
    add_body_p(
        doc,
        "Las pruebas de sondeo de puertos mediante Test-NetConnection arrojaron TcpTestSucceeded: True tanto para el puerto directo "
        "del broker (1884) como para el canal sujeto a deterioro del proxy (1883). Las evidencias completas de docker ps, logs y configuración "
        "de red se conservan en la carpeta evidence/01_infrastructure/."
    )

    # =========================================================================
    # SECCIÓN III: RESULTADOS DE LA SIMULACIÓN FACTORIAL 2x3
    # =========================================================================
    add_heading_1(doc, "III. Entregable 2: Resultados de la Simulación Funcional (Matriz 2x3)")
    add_body_p(
        doc,
        "Antes de disponer del hardware físico, la validez operacional del software y la instrumentación experimental se verificaron "
        "ejecutando de forma determinista la matriz factorial completa 2x3 (Arquitectura: A1, A2 x Condición de Red: B1, B2, B3). "
        "Las condiciones de red se aplicaron de forma real sobre el contenedor mep_net_proxy mediante el controlador host/network_control.py:"
    )
    add_body_p(
        doc,
        "• B1 (Canal Normal): Proxy activo sin alteración de tráfico.\n"
        "• B2 (Canal Degradado): Emulación mediante Linux tc netem con retardo de 200 ms, variación de retardo (jitter) de 50 ms y pérdida de paquetes de 10% (parámetros demostrativos congelados provisoriamente).\n"
        "• B3 (Comunicación Interrumpida): Pausa controlada del proxy de comunicación (docker pause mep_net_proxy) y posterior reanudación (docker unpause). No se califica erróneamente como «caída de Internet», sino como interrupción de la ruta de enlace con el broker."
    )

    add_heading_2(doc, "1. Tabla Oficial de Resultados de Simulación Funcional (Tabla 5 del Paper)")
    sim_tbl = doc.add_table(rows=7, cols=5)
    sim_widths = [1.1, 1.4, 1.4, 1.2, 1.4]
    sim_rows = [
        ("Condición", "I1 Latencia Decisión", "I2 Tiempo Respuesta", "I3 Continuidad", "I4_log Mitigación Lógica"),
        ("A1B1", "18.40 ms", "71.60 ms", "1 (Observada)", "1 (Activada)"),
        ("A1B2", "224.50 ms", "277.70 ms", "1 (Observada)", "1 (Activada)"),
        ("A1B3", "N/A (Timeout)", "N/A (Timeout)", "0 (Interrumpida)", "0 (No disparada)"),
        ("A2B1", "0.85 ms", "54.05 ms", "1 (Observada)", "1 (Activada)"),
        ("A2B2", "0.85 ms", "54.05 ms", "1 (Observada)", "1 (Activada)"),
        ("A2B3", "0.85 ms", "54.05 ms", "1 (Observada)", "1 (Activada)"),
    ]
    for r_idx, row in enumerate(sim_tbl.rows):
        for c_idx, val in enumerate(sim_rows[r_idx]):
            row.cells[c_idx].paragraphs[0].text = val
    style_table(sim_tbl, sim_widths)

    add_body_p(doc, "")

    add_callout(
        doc,
        "1. Demarcación de Tamaño Muestral: El cronograma formal fue generado provisionalmente para 180 ensayos (30 por celda); "
        "el tamaño muestral definitivo se establecerá tras la ejecución del pre-piloto mediante análisis de variabilidad y potencia estadística.\n"
        "2. Notación de Continuidad: Al haberse ejecutado una corrida de validación por celda (N = 1), el resultado de continuidad se reporta "
        "como evento observado (I3 = 1) o interrumpido (I3 = 0), no como un porcentaje del 100%.\n"
        "3. Interpretación de Resiliencia: La formulación correcta es: «La ruta crítica local de decisión de A2 permaneció operativa bajo el "
        "deterioro simulado de red en las tres condiciones evaluadas». La red sí impacta la telemetría y auditoría en la nube, pero no interviene en el disparo crítico.\n"
        "4. Estímulo Físico: Las referencias a la fase física se denominan formalmente «estímulo físico controlado bajo un protocolo apropiado "
        "de seguridad de laboratorio», prohibiendo el uso de aerosol libre en pruebas ordinarias.",
        title="REGLAS DE RIGOR METODOLÓGICO APLICADAS EN LA INTERPRETACIÓN DE LA TABLA 5"
    )

    add_heading_2(doc, "2. Gráficos Comparativos de Desempeño (Figuras 7 y 9)")
    add_figure_with_caption(
        doc,
        FIG7_PATH,
        "Figura 7. Comparación de la latencia de decisión (I1) entre A1 y A2 a través de las tres condiciones de red evaluadas."
    )
    add_figure_with_caption(
        doc,
        FIG9_PATH,
        "Figura 9. Continuidad operativa del bucle crítico (I3) bajo canal ideal (B1), degradado (B2) e interrumpido (B3)."
    )

    add_heading_2(doc, "3. Evidencias de Traza Temporal Generadas")
    add_body_p(
        doc,
        "En cada una de las 6 carpetas bajo evidence/02_simulation/{A1_B1, A1_B2, A1_B3, A2_B1, A2_B2, A2_B3}/ se preservaron de forma "
        "inmutable cuatro archivos probatorios: trial.csv (registro en esquema de 53 columnas), events.jsonl (traza de eventos con timestamp ISO y microsegundos), "
        "docker_state.txt (salud del proxy y configuración tc qdisc) y screenshot.png (curva temporal de concentración y eventos de disparo)."
    )
    add_figure_with_caption(
        doc,
        SIM_A1B1_SCREENSHOT,
        "Evidencia Temporal A1_B1: Traza de concentración de gas, arribo de telemetría, comando centralizado y mitigación GPIO en red normal.",
        width_in=5.4
    )
    add_figure_with_caption(
        doc,
        SIM_A2B3_SCREENSHOT,
        "Evidencia Temporal A2_B3: Demostración del lazo local edge mitigando en microsegundos ante colapso total de la ruta proxy.",
        width_in=5.4
    )

    # =========================================================================
    # SECCIÓN IV: ESQUEMA DE DATOS Y DOMINIOS DE RELOJ
    # =========================================================================
    add_heading_1(doc, "IV. Entregable 3: Esquema Estándar de Datos y Contrato de Reloj Monotónico")
    add_body_p(
        doc,
        "El esquema de datos científicos fue congelado con 53 columnas maestras en docs/EXPERIMENTAL_DATA_SCHEMA.md. "
        "El dataset unificado experimental_results.csv albergará tanto los ensayos simulados preliminares como los registros definitivos capturados durante la fase física:"
    )

    add_heading_2(doc, "1. Delimitación Estricta de Dominios de Reloj (Clock Domains)")
    add_body_p(
        doc,
        "Para erradicar cualquier error de deriva o desincronización entre el reloj del host (Windows/Linux) y el reloj del microcontrolador ESP32, "
        "se definió un contrato metrológico estricto dividido en dos dominios temporales ortogonales:"
    )
    add_body_p(
        doc,
        "1. Dominio de Reloj Monotónico Embebido (esp_timer_get_time(), microsegundos us):\n"
        "   - Gobierna todas las magnitudes de tiempo de reacción crítica: t_stimulus_us, t_threshold_us, t_decision_us y t_actuation_gpio_us.\n"
        "   - Contrato en A1: Cuando el comando centralizado arriba por MQTT al ESP32, el timestamp de arribo t_decision_us es capturado por el propio microcontrolador. "
        "De este modo, la latencia de decisión I1 = (t_decision - t_threshold) / 1000 y el tiempo de respuesta I2 = (t_actuation - t_stimulus) / 1000 "
        "se calculan íntegramente dentro del mismo reloj hardware del microcontrolador, eliminando el sesgo de reloj entre computadores.\n\n"
        "2. Dominio Monotónico del Host (time.monotonic_ns(), nanosegundos ns):\n"
        "   - Gobierna exclusivamente el indicador de recuperación tras restauración de enlace (I8):\n"
        "     I8 = (t1_first_valid_telemetry_ns - t0_broker_ready_ns) / 10^6 [ms]\n"
        "   - Ambos eventos (la reconexión del broker/proxy y el arribo del primer frame MQTT) ocurren en la pila del host, garantizando precisión sin cruzar dominios."
    )

    add_heading_2(doc, "2. Grupos de Variables del Diccionario de Datos (53 Columnas)")
    schema_tbl = doc.add_table(rows=7, cols=3)
    schema_widths = [1.8, 1.8, 2.9]
    schema_rows = [
        ("Grupo de Columnas", "Rango de N°", "Descripción y Variables Incluidas"),
        ("Identificación y Contexto", "Cols 1 - 6", "session_id, experimental_date, trial_id, block_id, pair_order, scenario_id"),
        ("Factores Experimentales", "Cols 7 - 16", "architecture_mode, network_condition, device_id, stimulus_id, stimulus_method, ground_truth_event, fault_class, parámetros B2"),
        ("Línea Base y Sensores", "Cols 17 - 28", "Tmax_ms, baseline_window_s, mq2_baseline, mq5_baseline, baseline_sd_mq2/5, washout_duration_s, lecturas pico y deltas"),
        ("Timestamps Hardware (us)", "Cols 29 - 33", "t_stimulus_us, t_threshold_us, t_decision_us, t_actuation_gpio_us, t_actuator_feedback_us"),
        ("Métricas e Indicadores", "Cols 34 - 48", "T_sensor_ms, I1_T_decision_ms, T_actuation_ms, I2_T_response_ms, predicted_state, I3, I4_gpio, I4_physical, I5 a I8"),
        ("Calidad y Validez", "Cols 49 - 53", "ambient_temp_c, ambient_rh_pct, trial_valid (0/1), exclusion_reason, notes"),
    ]
    for r_idx, row in enumerate(schema_tbl.rows):
        for c_idx, val in enumerate(schema_rows[r_idx]):
            row.cells[c_idx].paragraphs[0].text = val
    style_table(schema_tbl, schema_widths)

    add_body_p(doc, "")

    # =========================================================================
    # SECCIÓN V: IDENTIFICACIÓN Y BALANCEO PAREADO
    # =========================================================================
    add_heading_1(doc, "V. Entregable 4: Sistema de Identificación de Ensayos y Balanceo Pareado")
    add_body_p(
        doc,
        "Para prevenir sesgos derivados de la fatiga del sensor, la temperatura ambiental acumulada o la histéresis química, "
        "se diseñó un sistema taxonómico estricto implementado en host/trial_generator.py y documentado en docs/TRIAL_IDENTIFICATION_SYSTEM.md:"
    )
    add_body_p(
        doc,
        "• Estructura del Identificador Único: P01_{architecture}_{network}_R{rep:02d} (ejemplo: P01_A1_B2_R05).\n"
        "• Diseño en Bloques Pareados: Cada ensayo con la arquitectura A1 se empareja estrictamente con un ensayo bajo A2 bajo la misma condición de red.\n"
        "• Contrabalanceo Restringido: El orden interno de ejecución de cada par (A1 -> A2 vs A2 -> A1) se aleatoriza de forma balanceada (50% de cada tipo) para neutralizar efectos de orden.\n"
        "• Cronogramas Generados: Se produjeron config/trial_schedule_pilot.csv (12 ensayos para el prepiloto pareado) y config/trial_schedule_experiment.csv (180 ensayos provisionales para el experimento factorial formal)."
    )

    # =========================================================================
    # SECCIÓN VI: PROTOCOLOS PARA LA FASE FÍSICA (WARM-UP, BASELINE, SEGURIDAD)
    # =========================================================================
    add_heading_1(doc, "VI. Entregables 5, 6, 7 y 8: Protocolos para la Fase Física")
    add_body_p(
        doc,
        "Los protocolos que gobernarán la interacción con el prototipo físico una vez recibido el hardware fueron formalizados en "
        "docs/PREPILOT_PROTOCOL.md y docs/EXPERIMENTAL_CHECKLIST.md:"
    )

    add_heading_2(doc, "1. Entregable 5: Procedimiento de Recuperación y Preflight del Prototipo")
    add_body_p(
        doc,
        "Define la secuencia de verificación hardware antes de energizar: inspección de puertos seriales USB (COM), validación de cableado "
        "de divisores de tensión resistivos (MQ-2 a GPIO34, MQ-5 a GPIO35, relé/ventilador a GPIO26), y flasheo de firmware PlatformIO "
        "con credenciales WiFi locales configuradas de forma higiénica en firmware/include/mep_config_local.h (archivo excluido de Git)."
    )

    add_heading_2(doc, "2. Entregable 6: Caracterización del Warm-up Térmico de los Sensores")
    add_body_p(
        doc,
        "Los sensores SnO2 requieren alcanzar una temperatura de 300 a 400 °C mediante su resistencia calefactora interna. "
        "Se definió un protocolo de registro de calentamiento durante 30 minutos (1800 s) con el siguiente criterio formal de estabilización:"
    )
    add_body_p(
        doc,
        "Criterio de Estabilidad: |Delta_x / Delta_t| <= 3 cuentas ADC / minuto durante al menos 5 minutos consecutivos.\n"
        "Ninguna adquisición de baseline o ensayo experimental podrá iniciarse antes de satisfacer este criterio."
    )
    add_figure_with_caption(
        doc,
        FIG6_PATH,
        "Figura 6. Curva de estabilización térmica y warm-up de los sensores MQ-2 y MQ-5 delimitando la región basal reproducible."
    )

    add_heading_2(doc, "3. Entregable 7: Adquisición Reproducible del Baseline Dinámico")
    add_body_p(
        doc,
        "Tras alcanzar estabilidad térmica, se adquiere la línea base durante una ventana de W_b = 30 segundos (300 muestras a 10 Hz):\n"
        "b_i = (1/n) * sum(x_{i,k}), guardando la media basal y su desviación estándar (baseline_sd_mq2, baseline_sd_mq5). "
        "Durante el ensayo, la señal procesada corresponde al delta dinámico Delta_i(t) = x_i(t) - b_i. "
        "La clasificación de riesgo se calcula mediante la envolvente máxima Delta_max = max(Delta_MQ2, Delta_MQ5), adoptando umbrales provisorios: "
        "NORMAL (< 150 cuentas), WARNING (150 a 399 cuentas) y ALERT (>= 400 cuentas)."
    )

    add_heading_2(doc, "4. Entregable 8: Verificación Basal de Falsas Alarmas (I5)")
    add_body_p(
        doc,
        "Previo a la aplicación de gas, el banco se operará en estado basal durante 10 minutos. Cualquier transición espontánea a WARNING o ALERT "
        "sin estímulo se computará como falsa alarma (I5), permitiendo calcular la tasa basal de error espurio antes de iniciar los ensayos con gas."
    )

    # =========================================================================
    # SECCIÓN VII: PROTOCOLO DEL PREPILOTO Y SELECCIÓN DE B2
    # =========================================================================
    add_heading_1(doc, "VII. Entregables 9 y 10: Protocolo del Pre-Piloto Físico y Selección de B2")
    add_body_p(
        doc,
        "El pre-piloto físico consistirá en 8 a 10 bloques pareados balanceados (16 a 20 ensayos). Su objetivo no es declarar superioridad "
        "de A2, sino levantar parámetros empíricos reales:"
    )
    add_body_p(
        doc,
        "1. Conocer la variabilidad estocástica real de la latencia en milisegundos.\n"
        "2. Evaluar el tiempo de venteo (washout) necesario entre ensayos (estimado en 120 s) para retorno garantizado al baseline.\n"
        "3. Calibrar científicamente la severidad del tratamiento B2:\n"
        "   - En el simulador se utilizó provisionalmente: delay = 200 ms, jitter = 50 ms, loss = 10%.\n"
        "   - En el pre-piloto físico se medirá qué retardo introduce degradación sin provocar desconexión total por timeout, satisfaciendo la relación conceptual B1 < B2 < B3.\n"
        "   - Los parámetros definitivos de B2 se congelarán antes del inicio del experimento formal de 180 ensayos, evitando alterar el tratamiento a posteriori."
    )

    # =========================================================================
    # SECCIÓN VIII: INDICADORES FORMALES Y MITIGACIÓN
    # =========================================================================
    add_heading_1(doc, "VIII. Entregables 11, 12 y 13: Diseño Factorial, Indicadores y Mitigación")
    add_body_p(
        doc,
        "El estudio experimental contrasta dos factores controlados: Arquitectura A = {A1, A2} y Canal de Red B = {B1, B2, B3}. "
        "El desempeño se evalúa mediante 8 indicadores cuantitativos formulados matemáticamente en docs/SOFTWARE_AND_SIMULATION_VALIDATION_REPORT.md:"
    )

    ind_tbl = doc.add_table(rows=9, cols=4)
    ind_widths = [0.8, 1.8, 2.3, 1.6]
    ind_rows = [
        ("ID", "Indicador", "Definición Matemática", "Unidad / Dominio"),
        ("I1", "Latencia de Decisión", "I1 = (t_decision - t_threshold) / 1000", "Milisegundos (ms)"),
        ("I2", "Tiempo de Respuesta", "I2 = (t_actuation - t_stimulus) / 1000", "Milisegundos (ms)"),
        ("I3", "Continuidad Operativa", "I3 in {0, 1} (Disponibilidad del lazo crítico)", "Binario (0 / 1)"),
        ("I4_log", "Mitigación Lógica", "I4_log in {0, 1} (GPIO26 en HIGH dentro de Tmax)", "Binario (0 / 1)"),
        ("I4_phy", "Mitigación Física", "Verificación mediante sensor externo independiente", "Categórico ('NA' estricto)"),
        ("I5", "Tasa de Falsas Alarmas", "Alertas no justificadas en sesión basal", "Tasa / Conteo"),
        ("I6", "Tolerancia a Fallos", "Rechazo de frames corruptos o desconexión", "Binario / Clase"),
        ("I7", "Seguridad de Comandos", "Rechazo de comando OFF durante estado de ALERTA", "Binario (0 / 1)"),
    ]
    for r_idx, row in enumerate(ind_tbl.rows):
        for c_idx, val in enumerate(ind_rows[r_idx]):
            row.cells[c_idx].paragraphs[0].text = val
    style_table(ind_tbl, ind_widths)

    add_body_p(doc, "")

    add_callout(
        doc,
        "Regla de Mitigación Física: En ningún caso la activación lógica del actuador (GPIO26 = HIGH) se asimilará automáticamente "
        "a mitigación física efectiva (flujo real de extracción o corte de solenoide). El campo I4_physical_mitigation permanecerá "
        "estrictamente en 'NA' hasta incorporar un transductor físico independiente (sensor de flujo de aire o tacómetro óptico) en la fase final.",
        title="REGLA NORMATIVA DE INTEGRIDAD DE ACTUACIÓN"
    )

    # =========================================================================
    # SECCIÓN IX: PIPELINE ESTADÍSTICO E INFERENCIA
    # =========================================================================
    add_heading_1(doc, "IX. Entregable 14: Pipeline de Análisis Estadístico e Inferencia")
    add_body_p(
        doc,
        "Para el procesamiento de los datos una vez capturado el dataset físico, se desarrolló la suite scripts/analyze_results.py. "
        "El análisis no aplica pruebas ciegas, sino que evalúa la estructura de las distribuciones empíricas:"
    )
    add_body_p(
        doc,
        "1. Evaluación de Normalidad: Prueba de Shapiro-Wilk sobre los residuos de cada celda experimental.\n"
        "2. Comparaciones Continuas Pareadas (I1, I2): Paired t-test si se satisface normalidad; prueba no paramétrica de Wilcoxon signed-rank en caso de asimetría o colas pesadas.\n"
        "3. Comparaciones Binarias Pareadas (I3, I4): Prueba exacta de McNemar evaluando pares discordantes bajo canal degradado o interrumpido (B3).\n"
        "4. Control de Tasa de Falso Descubrimiento: Corrección secuencial de Holm-Bonferroni para comparaciones múltiples familiares.\n"
        "5. Modelado Jerárquico: Modelos Lineales Mixtos (LMM) para latencia y GLMM logístico con efectos aleatorios por bloque experimental."
    )

    # =========================================================================
    # SECCIÓN X: ARTEFACTOS NORMATIVOS PARA EL PAPER (TABLAS I-IV)
    # =========================================================================
    add_heading_1(doc, "X. Entregables 15 y 16: Artefactos Oficiales para el Manuscrito")
    add_body_p(
        doc,
        "Se generaron las tablas formales en formato LaTeX IEEE y Markdown bajo paper_artifacts/tables/ para incorporación directa en el manuscrito:"
    )
    add_body_p(
        doc,
        "• Tabla I: Especificaciones de Hardware y Plataforma Sensora (ESP32-WROOM-32, MQ-2, MQ-5, divisores de tensión, EMQX 5.3.2).\n"
        "• Tabla II: Diseño Factorial 2x3 (Niveles arquitectónicos y operacionales de red).\n"
        "• Tabla III: Indicadores de Desempeño y Métricas de Confiabilidad.\n"
        "• Tabla IV: Plantilla Oficial de Resultados Experimentales (protegida normativamente contra relleno con datos sintéticos)."
    )

    # =========================================================================
    # SECCIÓN XI: CHECKLIST EXPERIMENTAL DE ACEPTACIÓN
    # =========================================================================
    add_heading_1(doc, "XI. Checklist Experimental de Aceptación Pre-Física (9 Puntos)")
    add_body_p(
        doc,
        "Antes de energizar el banco experimental con el prototipo físico, se auditarán obligatoriamente los 9 puntos normativos "
        "establecidos en docs/EXPERIMENTAL_CHECKLIST.md:"
    )

    chk_tbl = doc.add_table(rows=10, cols=3)
    chk_widths = [0.8, 3.7, 2.0]
    chk_rows = [
        ("N°", "Criterio Normativo de Aceptación", "Mecanismo de Verificación"),
        ("1", "Acondicionamiento de Señal ADC (divisor resistivo <= 3.3V)", "Multímetro digital en terminales GPIO34 y GPIO35"),
        ("2", "Calibración del ADC ESP32 y Lectura Basal Estable", "Sonda serial 115200 baudios | sigma <= 5 cuentas"),
        ("3", "Integridad del Driver GPIO26 (Actuador de Mitigación)", "Osciloscopio / multímetro: 0V (reposo), 3.3V (disparo)"),
        ("4", "Infraestructura Docker activa y puertos 1883/1884 vinculados", "scripts/prepilot_audit.py (Docker check)"),
        ("5", "Control de Red tc netem operacional en mep_net_proxy", "host/network_control.py (inspect_qdisc)"),
        ("6", "Servicio Centralizado de Decisión A1 activo en Docker", "mep_decision_service suscrito a glp/+/telemetry"),
        ("7", "Aislamiento de la Ruta Local A2 independiente de red", "Verificado en suite automatizada (148 tests passed)"),
        ("8", "Protocolo de Seguridad de Laboratorio y Venteo", "Ventilación forzada operativa, protocolo de gas seguro"),
        ("9", "Pipeline de Registro Automático en CSV de 53 columnas", "scripts/log_trial.py validando campos obligatorios"),
    ]
    for r_idx, row in enumerate(chk_tbl.rows):
        for c_idx, val in enumerate(chk_rows[r_idx]):
            row.cells[c_idx].paragraphs[0].text = val
    style_table(chk_tbl, chk_widths)

    add_body_p(doc, "")

    # =========================================================================
    # SECCIÓN XII: ESTADO DEL MANUSCRITO Y HOJA DE RUTA
    # =========================================================================
    add_heading_1(doc, "XII. Entregable 17: Estado de Actualización del Manuscrito y Hoja de Ruta")
    add_body_p(
        doc,
        "La integración entre la plataforma experimental implementada y el avance del manuscrito del paper "
        "(Paper_JART_2do_Avance_GLPIoT.docx) concluyó exitosamente:"
    )
    add_body_p(
        doc,
        "1. Reemplazo de Sección VI Genérica: Se eliminaron las descripciones tentativas previas y se insertó la Tabla 5 con los resultados "
        "funcionales exactos de simulación, junto a las Figuras 7 y 9 y el texto de interpretación científica rigurosa.\n"
        "2. Verificación Exhaustiva de Software: Los 148 tests automatizados ejecutados en pytest (148 passed, 1 skipped pendiente de hardware) "
        "validan la reproducibilidad y estabilidad de la pila computacional.\n"
        "3. Desacoplamiento del Gemelo Digital: Se aisló completamente el subproyecto exposis_twin/ (con su frontend WebGL 3D, WebSocket :8765, "
        "dispositivo demo-twin-01 y playbook de stand), asegurando que ninguna acción demostrativa contamine los registros científicos del paper."
    )

    add_heading_2(doc, "Hoja de Ruta Inmediata para la Llegada del Hardware")
    add_body_p(
        doc,
        "Tan pronto se disponga del prototipo físico en laboratorio, el equipo de investigación procederá bajo la siguiente secuencia estricta:\n"
        "1. Detección de puerto serie: [System.IO.Ports.SerialPort]::GetPortNames() (ej. COM5).\n"
        "2. Configuración WiFi local en firmware/include/mep_config_local.h.\n"
        "3. Flasheo de firmware: pio run -d firmware -e esp32dev -t upload.\n"
        "4. Auditoría de pre-vuelo: Validación de los 9 puntos del checklist experimental.\n"
        "5. Pre-piloto físico pareado: Ejecución de 8 a 10 bloques pareados mediante scripts/log_trial.py.\n"
        "6. Caracterización térmica MQ y congelamiento definitivo de la condición degradada B2.\n"
        "7. Determinación del tamaño muestral formal n mediante análisis de potencia sobre la variabilidad observada.\n"
        "8. Ejecución del experimento principal 2x3 y generación del dataset definitivo experimental_results.csv."
    )

    add_body_p(doc, "")

    # Save to both paths
    OUTPUT_DOCX_PROJECT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT_DOCX_PROJECT))
    print(f"[+] Saved project copy: {OUTPUT_DOCX_PROJECT}")

    try:
        shutil.copyfile(OUTPUT_DOCX_PROJECT, OUTPUT_DOCX_DOWNLOADS)
        print(f"[+] Saved downloads copy: {OUTPUT_DOCX_DOWNLOADS}")
    except Exception as exc:
        print(f"[-] Could not copy to Downloads: {exc}")

    print("[+] Word Document generation finished successfully!")


if __name__ == "__main__":
    build_deliverables_document()
