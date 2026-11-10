"""Update all 3 DOCX documents with the physical experimental campaign results (N=36 definitive + N=6 prepilot)
while preserving all existing document formatting, styles, fonts, and layout."""

from __future__ import annotations

from pathlib import Path
import shutil
import docx
from docx.shared import Inches, Pt

BRAIN_DIR = Path(r"C:\Users\Diego\.gemini\antigravity\brain\07961093-a382-49bf-bb1c-a8c09424c9ef")
UPLOAD_DIR = BRAIN_DIR / ".user_uploaded"
SENSOR_DIR = Path(r"c:\Users\Diego\Downloads\sensor")
REPO_DIR = SENSOR_DIR / "mep-glp-iot"

FIG_WARMUP = REPO_DIR / "paper_artifacts" / "figures" / "Figure_6_Sensor_Warmup_Characterization.png"
FIG_LATENCY = REPO_DIR / "paper_artifacts" / "figures" / "Figure_7_Decision_Latency_Comparison.png"
FIG_CONTINUITY = REPO_DIR / "paper_artifacts" / "figures" / "Figure_9_Operational_Continuity.png"
FIG_A1_B3 = REPO_DIR / "trials" / "EXP_A1_B3_R01" / "screenshot.png"
FIG_A2_B3 = REPO_DIR / "trials" / "EXP_A2_B3_R01" / "screenshot.png"


def set_para_text_keep_format(para: docx.text.paragraph.Paragraph, new_text: str) -> None:
    """Replaces paragraph text while keeping the first run's font formatting."""
    if not para.runs:
        para.text = new_text
        return
    para.runs[0].text = new_text
    for r in para.runs[1:]:
        r.text = ""


def set_cell_text_keep_format(cell: docx.table._Cell, new_text: str) -> None:
    if not cell.paragraphs:
        cell.text = new_text
        return
    set_para_text_keep_format(cell.paragraphs[0], new_text)
    for p in cell.paragraphs[1:]:
        set_para_text_keep_format(p, "")


def replace_part_blob(doc: docx.Document, rId: str, image_path: Path) -> None:
    part = doc.part.related_parts[rId]
    part._blob = image_path.read_bytes()


def update_paper_jart() -> None:
    src = UPLOAD_DIR / "media_1794204762746_a754b568.docx"
    doc = docx.Document(str(src))

    # Update paragraphs with physical experimental results
    para_updates = {
        3: "*Autor de correspondencia: dcubam@unitru.edu.pe (D. J. Cuba Moya)",
        5: (
            "Este estudio presenta y evalúa experimentalmente una arquitectura del Internet de las Cosas (IoT) "
            "edge-autónoma para la detección de fugas de GLP y la mitigación lógica en pequeñas cocinas comerciales "
            "con múltiples puntos de cocción. La plataforma compara una arquitectura centralizada mediada por broker (A1) "
            "con una arquitectura edge-autónoma (A2) bajo condiciones de comunicación normal (B1), degradada (B2: 200 ms "
            "de retardo, 50 ms de jitter y 10 % de pérdida) e interrumpida (B3). Un nodo físico ESP32-WROOM-32 adquiere "
            "señales analógicas a 10 Hz de sensores MQ-2 (GPIO34) y MQ-5 (GPIO35), caracteriza su línea base en aire limpio "
            "(MQ-2: 851.57 ± 8.60 ADC; MQ-5: 888.03 ± 7.50 ADC; 0 falsas alarmas) y ejecuta una máquina de estados "
            "determinista en un único dominio monotónico de reloj (esp_timer_get_time()). La infraestructura MQTT se "
            "soporta mediante EMQX 5.3.2, un proxy de deterioro de red con tc netem en Docker y un servicio centralizado "
            "de decisión. Tras un prepiloto físico de 6 ensayos pareados, se ejecutó la campaña experimental definitiva "
            "con N = 36 ensayos pareados contrabalanceados (6 bloques × 3 condiciones de red × 2 arquitecturas). "
            "En B1, A2 redujo la latencia de decisión (I1) de 20.32 ± 1.43 ms a 0.82 ± 0.12 ms (p_Holm = 8.23 × 10^-7) "
            "y el tiempo de respuesta (I2) de 73.20 ± 2.35 ms a 53.66 ± 1.72 ms. En B2, A1 se degradó a I1 = 238.40 ± 12.72 ms "
            "e I2 = 290.64 ± 13.15 ms, mientras A2 mantuvo I1 = 0.84 ± 0.09 ms e I2 = 53.03 ± 1.75 ms (p_Holm = 3.51 × 10^-7). "
            "Bajo interrupción total de red (B3), A1 sufrió pérdida total de continuidad (0 %, timeout > 1000 ms), mientras "
            "A2 preservó el 100 % de continuidad operativa y activación lógica en GPIO26 (I1 = 0.76 ± 0.08 ms; prueba exacta "
            "de McNemar p = 0.03125), verificando además el rechazo de tramas malformadas (I6 = 1), comandos inseguros (I7 = 1) "
            "y un tiempo de recuperación de red I8 entre 23.02 ms y 76.08 ms."
        ),
        11: (
            "Por ello, este trabajo se centra en la resiliencia arquitectónica y en la evaluación empírica de su desempeño "
            "temporal y continuidad operativa, sin afirmar una medición química calibrada en ppm. La plataforma implementada "
            "compara una arquitectura centralizada mediada por broker (A1) con una arquitectura edge-autónoma (A2) sobre el "
            "prototipo físico ESP32-WROOM-32 conectado a los sensores MQ-2 y MQ-5 y a la infraestructura MQTT contenerizada. "
            "El estudio cuantifica experimentalmente cómo la degradación (B2) y la interrupción de la red (B3) afectan la "
            "latencia del lazo crítico de decisión (I1), el tiempo de respuesta total (I2), la continuidad operativa (I3), "
            "la mitigación lógica en GPIO26 (I4_gpio), la estabilidad de línea base sin falsas alarmas (I5), el rechazo de "
            "fallos/comandos inseguros (I6, I7) y el tiempo de recuperación de telemetría (I8)."
        ),
        46: (
            "B1 representa el estado de comunicación de referencia sin deterioro introducido intencionalmente (qdisc noqueue, "
            "100 % de entrega). B2 introduce un deterioro controlado y reproducible mediante tc netem en el contenedor proxy "
            "(retardo de 200 ms, jitter de 50 ms y pérdida de paquetes del 10 %, fijados tras la verificación preflight y el "
            "prepiloto físico). B3 representa una interrupción reproducible de la ruta de comunicación entre el nodo físico y "
            "la infraestructura mediada por broker mediante la pausa controlada del contenedor mep_net_proxy (100 % de pérdida "
            "de paquetes en la ruta hacia el broker mientras EMQX y el host permanecen activos)."
        ),
        55: (
            "Se ejecutó inicialmente un prepiloto físico de 6 ensayos pareados (1 bloque contrabalanceado por cada condición "
            "B1, B2 y B3) junto con una caracterización continua de warm-up y línea base en aire limpio (691 tramas a 10 Hz) "
            "para verificar el pipeline temporal en microsegundos, confirmar la estabilidad basal y fijar los parámetros de red. "
            "Posteriormente, se ejecutó la campaña experimental definitiva compuesta por N = 36 ensayos físicos válidos "
            "(6 bloques pareados contrabalanceados A1_then_A2 / A2_then_A1 × 3 condiciones de red × 2 arquitecturas)."
        ),
        65: (
            "El nodo experimental registra en microsegundos la conmutación eléctrica real del pin de mitigación lógica GPIO26 "
            "(I4_gpio_mitigation = 1 cuando conmuta a HIGH 3.3 V dentro de Tmax = 1000 ms). Esto demuestra instrumentalmente "
            "que el microcontrolador ejecutó la orden de actuación física en el pin de salida, pero no demuestra por sí mismo "
            "el caudal mecánico de un extractor o el cierre físico de una electroválvula. El canal GPIO32 queda reservado para "
            "un transductor secundario independiente (corriente o flujo de aire), por lo que el estudio separa rigurosamente "
            "la mitigación lógica verificada (I4_gpio_mitigation) de la confirmación mecánica independiente (I4_physical_mitigation = NA)."
        ),
        66: "6. Resultados experimentales físicos y análisis estadístico",
        67: "6.1 Caracterización de sensores (MQ-2 y MQ-5), línea base y verificación de red",
        68: (
            "Previo a la ejecución de los bloques comparativos, se realizó la caracterización física del nodo esp32-01 (COM5, "
            "115200 bps) capturando 691 tramas estructuradas a 10 Hz durante el encendido y estabilización térmica. La tasa de "
            "deriva |Δx/Δt| convergió por debajo del criterio de estabilidad (≤ 30 cuentas ADC/min) para ambos sensores. En la "
            "ventana de línea base en aire limpio se obtuvo una media de 851.57 ± 8.60 cuentas ADC para el sensor MQ-2 (GPIO34) "
            "y de 888.03 ± 7.50 cuentas ADC para el sensor MQ-5 (GPIO35), registrándose cero falsas alarmas (I5 = 0) frente a "
            "los umbrales diferenciales de WARNING (Δ ≥ 150 ADC) y ALERT (Δ ≥ 400 ADC). En la verificación preflight de red "
            "(network_preflight.csv), B1 operó con 0 % de pérdida (qdisc noqueue), B2 verificó la regla activa tc netem "
            "(delay 200ms 50ms loss 10%) y B3 confirmó una pérdida del 100 % con mep_net_proxy en pausa."
        ),
        69: "6.2 Desempeño en el prepiloto físico y campaña experimental definitiva (Matriz 2 × 3)",
        70: (
            "En el prepiloto físico (N = 6 ensayos, prepilot_results.csv) y en la campaña experimental definitiva (N = 36 ensayos "
            "válidos, experimental_results.csv), todas las marcas temporales t_stimulus_us, t_threshold_us, t_decision_us y "
            "t_actuation_gpio_us se capturaron en el reloj monotónico de hardware del ESP32 (esp_timer_get_time()). Bajo B1, "
            "la arquitectura centralizada A1 completó el lazo por el broker EMQX en I1 = 20.32 ± 1.43 ms (tiempo de respuesta "
            "total I2 = 73.20 ± 2.35 ms), mientras que la arquitectura edge-autónoma A2 resolvió la decisión localmente en el "
            "microcontrolador en I1 = 0.82 ± 0.12 ms (I2 = 53.66 ± 1.72 ms). Bajo red degradada B2, la latencia de decisión de "
            "A1 se incrementó drásticamente hasta I1 = 238.40 ± 12.72 ms (I2 = 290.64 ± 13.15 ms) por efecto del retardo y "
            "retransmisiones en el enlace MQTT, mientras que A2 permaneció inmune al deterioro de red con I1 = 0.84 ± 0.09 ms "
            "(I2 = 53.03 ± 1.75 ms). Bajo interrupción total de la ruta hacia el broker (B3), A1 no logró recibir el comando "
            "centralizado dentro del umbral crítico (Tmax = 1000 ms), cayendo al 0 % de continuidad operativa (I3 = 0) y 0 % de "
            "actuación en GPIO26 (I4_gpio = 0). En contraste, A2 mantuvo el 100 % de continuidad (I3 = 1) y el 100 % de mitigación "
            "lógica en GPIO26 (I4_gpio = 1) con I1 = 0.76 ± 0.08 ms e I2 = 53.28 ± 1.87 ms."
        ),
        71: "Tabla 5. Resultados experimentales físicos en la matriz 2 × 3 (Campaña definitiva, N = 36 ensayos válidos, 6 bloques pareados).",
        72: (
            "Nota: Valores expresados como Media ± DE (n = 6 pares por condición de red). En todos los ensayos físicos "
            "I4_physical_mitigation = NA por ausencia de transductor secundario en GPIO32. Parámetros B2 fijados en 200 ms delay, "
            "50 ms jitter y 10 % loss."
        ),
        73: "6.3 Análisis estadístico inferencial (Shapiro-Wilk, t-Student pareada, Holm-Bonferroni y McNemar)",
        74: (
            "La evaluación de normalidad mediante Shapiro-Wilk sobre los grupos de la campaña definitiva confirmó compatibilidad "
            "con la distribución normal (p ≥ 0.05) en todas las condiciones comparables de B1 y B2 (W entre 0.8532 y 0.9819). "
            "En consecuencia, se aplicó la prueba t de Student pareada con corrección step-down de Holm-Bonferroni para controlar "
            "la tasa de error familiar (FWER). En B1, la reducción de latencia de decisión (I1: 20.32 ms vs. 0.82 ms) resultó "
            "altamente significativa (t = 34.039, p_crudo = 4.12 × 10^-7, p_Holm = 8.23 × 10^-7), al igual que la reducción en el "
            "tiempo de respuesta total (I2: 73.20 ms vs. 53.66 ms; t = 22.702, p_Holm = 3.08 × 10^-6). En B2, la superioridad "
            "temporal de A2 frente a A1 alcanzó una magnitud aún mayor tanto en I1 (238.40 ms vs. 0.84 ms; t = 45.714, "
            "p_Holm = 3.51 × 10^-7) como en I2 (290.64 ms vs. 53.03 ms; t = 46.406, p_Holm = 3.51 × 10^-7). Para la condición "
            "de corte de red B3, la prueba exacta de McNemar sobre los 6 bloques pareados (6 pares discordantes donde A2 = 1 y "
            "A1 = 0, b = 6, c = 0) demostró una diferencia estadísticamente significativa en la continuidad operativa (I3) y "
            "en la mitigación lógica (I4_gpio) a favor de la arquitectura edge-autónoma A2 (p = 0.03125 < 0.05)."
        ),
        75: "6.4 Pruebas de resiliencia, seguridad operacional y tiempo de recuperación (I6, I7, I8)",
        76: (
            "Adicionalmente a la matriz principal, se ejecutaron los ensayos de robustez y seguridad sobre el prototipo físico "
            "(robustness_tests.csv). En el escenario S6a (inyección de payload JSON truncado/malformado) y S6b (comando "
            "SET_RISK_STATE con estado inexistente INVALID_STATE), el firmware del ESP32 rechazó determinísticamente el 100 % "
            "de las tramas inválidas (I6_invalid_rejected = 1) emitiendo el evento ACK con estado REJECTED (MALFORMED_JSON e "
            "INVALID_TARGET_STATE) sin corromper la máquina de estados finitos. En el escenario S7 (intento de comando remoto "
            "inseguro para forzar NORMAL mientras persiste una condición de alerta activa en A2), el nodo bloqueó la anulación "
            "(I7_unsafe_cmd_rejected = 1, razón ACTIVE_ALERT). Finalmente, en las pruebas de recuperación tras corte de red (S5, "
            "transición B3 → B1 al reanudar mep_net_proxy), el tiempo de restablecimiento del flujo de telemetría válida (I8) "
            "promedió 58.04 ± 30.33 ms (rango: 23.02 ms a 76.08 ms), sin pérdida del estado local de protección."
        ),
        77: "6.5 Auditoría de trazabilidad e integridad experimental",
        78: (
            "La totalidad de la campaña física superó los 8 criterios de la auditoría automatizada de prontitud y rigor "
            "experimental (scripts/prepilot_audit.py → 8/8 PASS en docs/PREPILOT_READINESS.md) y las 110 pruebas automatizadas "
            "de la suite pytest. Cada uno de los 42 ensayos ejecutados (6 de prepiloto y 36 definitivos) cuenta con su carpeta "
            "de evidencia individual en trials/<trial_id>/ conteniendo el log serial crudo del ESP32, la traza de eventos JSONL, "
            "la inspección del estado de contenedores/netem, la gráfica temporal del ensayo y el registro validado de 53 columnas."
        ),
        79: "Evidencia física trazable: 42 ensayos instrumentados en hardware real (6 prepiloto + 36 campaña definitiva)",
        80: "7. Conclusiones, limitaciones metodológicas y trabajo futuro",
        81: (
            "Los resultados experimentales sobre el prototipo físico demuestran de forma concluyente que la arquitectura "
            "edge-autónoma (A2) desacopla exitosamente el lazo crítico de seguridad de la disponibilidad e inestabilidad del "
            "enlace MQTT. Mientras la arquitectura centralizada (A1) incrementa su latencia de decisión más de 11 veces bajo "
            "degradación moderada de red (de 20.32 ms en B1 a 238.40 ms en B2) y colapsa por completo ante la interrupción del "
            "canal (0 % de continuidad en B3), la arquitectura A2 mantiene una latencia de decisión local sub-milisegundo "
            "(0.76 ms a 0.84 ms) y un 100 % de continuidad operativa y activación de GPIO26 en todos los regímenes de red "
            "(p_Holm < 10^-6 en latencia; McNemar p = 0.03125 en continuidad)."
        ),
        82: (
            "Como primera limitación metodológica declarada con rigor, las mediciones de los sensores MQ-2 y MQ-5 se reportan "
            "exclusivamente en cuentas crudas del ADC de 12 bits (0–4095) y desviaciones diferenciales respecto de la línea base "
            "adquirida en aire limpio (Δ = x − b), absteniéndose de extrapolar concentraciones químicas absolutas en ppm o %LEL "
            "que requerirían calibración con mezclas certificadas de gas patrón. Como segunda limitación, si bien se verificó "
            "en microsegundos la conmutación eléctrica del pin de actuación GPIO26 (I4_gpio_mitigation = 1), el banco actual no "
            "incorpora aún el sensor físico secundario en GPIO32 (sensor de corriente INA219 o caudalímetro de aire) para "
            "confirmar mecánicamente el flujo de extracción, por lo que I4_physical_mitigation se mantiene explícitamente como NA."
        ),
        83: (
            "Como trabajo futuro para la extensión industrial del sistema, se contempla: (i) acoplar la etapa de potencia con "
            "extractor axial y electroválvula solenoide junto con el transductor de retroalimentación física en GPIO32 para "
            "cerrar la métrica I4_physical_mitigation; (ii) realizar pruebas en cámara de exposición controlada con concentración "
            "certificada de GLP para construir curvas de calibración psicrométrica; y (iii) escalar la topología a una red "
            "multinodo de cocinas comerciales coordinada mediante EMQX conservando la autonomía local de cada nodo en el borde."
        ),
    }

    for idx, text in para_updates.items():
        set_para_text_keep_format(doc.paragraphs[idx], text)

    # Update Table 0 (Table 1 in caption: Comparación arquitectónica entre A1 y A2)
    t0 = doc.tables[0]
    set_cell_text_keep_format(t0.cell(1, 1), "Sensor → ESP32 → Proxy → EMQX → Servicio de decisión → EMQX → ESP32 → GPIO26")
    set_cell_text_keep_format(t0.cell(1, 2), "Sensor → ESP32 → Decisión local en borde → GPIO26 (MQTT asíncrono en paralelo)")
    set_cell_text_keep_format(t0.cell(4, 1), "Validada físicamente (N = 36): I1 = 20.32 ms (B1), 238.40 ms (B2), Timeout 0 % (B3)")
    set_cell_text_keep_format(t0.cell(4, 2), "Validada físicamente (N = 36): I1 = 0.82 ms (B1), 0.84 ms (B2), 0.76 ms y 100 % continuidad (B3)")

    # Update Table 4 (Table 5 in caption: Resultados experimentales en la matriz 2 x 3)
    t4 = doc.tables[4]
    rows_t4 = [
        ("Condición", "I1 Latencia de decisión (ms)", "I2 Tiempo de respuesta (ms)", "I3 Continuidad", "I4_log Mitigación GPIO26"),
        ("A1B1 (n = 6)", "20.32 ± 1.43 ms", "73.20 ± 2.35 ms", "100 % (6/6)", "100 % (6/6)"),
        ("A1B2 (n = 6)", "238.40 ± 12.72 ms", "290.64 ± 13.15 ms", "100 % (6/6)", "100 % (6/6)"),
        ("A1B3 (n = 6)", "N/D - Timeout (>1000 ms)", "N/D - Timeout (>1000 ms)", "0 % (0/6)", "0 % (0/6)"),
        ("A2B1 (n = 6)", "0.82 ± 0.12 ms", "53.66 ± 1.72 ms", "100 % (6/6)", "100 % (6/6)"),
        ("A2B2 (n = 6)", "0.84 ± 0.09 ms", "53.03 ± 1.75 ms", "100 % (6/6)", "100 % (6/6)"),
        ("A2B3 (n = 6)", "0.76 ± 0.08 ms", "53.28 ± 1.87 ms", "100 % (6/6)", "100 % (6/6)"),
    ]
    for r_idx, r_vals in enumerate(rows_t4):
        for c_idx, val in enumerate(r_vals):
            set_cell_text_keep_format(t4.cell(r_idx, c_idx), val)

    # Save updated Paper JART DOCX
    out_paths = [
        SENSOR_DIR / "Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx",
        REPO_DIR / "Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx",
    ]
    for p in out_paths:
        doc.save(str(p))
    print("[+] Updated Paper_JART_2do_Avance_GLPIoT_ES_FINAL.docx")


def update_informe_examen_parcial() -> None:
    src = UPLOAD_DIR / "media_1794204762731_0bf2e694.docx"
    doc = docx.Document(str(src))

    # Replace embedded figures with the newly generated physical campaign figures
    replace_part_blob(doc, "rId8", FIG_LATENCY)
    replace_part_blob(doc, "rId9", FIG_CONTINUITY)
    replace_part_blob(doc, "rId10", FIG_A1_B3)
    replace_part_blob(doc, "rId11", FIG_A2_B3)

    para_updates = {
        45: "CAPÍTULO V. RESULTADOS EXPERIMENTALES FÍSICOS\t24",
        73: (
            "El presente informe documenta la implementación y validación experimental física de una arquitectura IoT "
            "para detección y mitigación de fugas de gas licuado de petróleo (GLP), comparando una arquitectura centralizada "
            "mediada por MQTT (A1) con una arquitectura edge-autónoma (A2). La plataforma experimental integra un nodo físico "
            "ESP32-WROOM-32 (COM5) con sensores MQ-2 (GPIO34) y MQ-5 (GPIO35), actuador lógico en GPIO26, broker EMQX 5.3.2, "
            "un proxy de deterioro de red basado en tc netem (Docker) y un servicio central de decisión. Se realizó la "
            "caracterización física de warm-up y línea base en aire limpio (691 tramas a 10 Hz: MQ-2 = 851.57 ± 8.60 ADC, "
            "MQ-5 = 888.03 ± 7.50 ADC, 0 falsas alarmas I5 = 0), seguida de un prepiloto físico (N = 6 ensayos pareados) y "
            "la campaña experimental definitiva con N = 36 ensayos físicos válidos (6 bloques pareados contrabalanceados × "
            "3 condiciones de red B1, B2 y B3 × 2 arquitecturas). En la campaña definitiva, A1 registró una latencia de "
            "decisión (I1) de 20.32 ± 1.43 ms en B1 y 238.40 ± 12.72 ms en B2, sufriendo timeout total (0 % de continuidad) "
            "en B3; en contraste, A2 registró 0.82 ± 0.12 ms en B1, 0.84 ± 0.09 ms en B2 y 0.76 ± 0.08 ms en B3, manteniendo "
            "100 % de continuidad operativa (I3 = 1) y 100 % de mitigación lógica en GPIO26 (I4_gpio = 1). El tiempo de respuesta "
            "total (I2) fue de 73.20 ± 2.35 ms (B1) y 290.64 ± 13.15 ms (B2) para A1, frente a 53.66 ± 1.72 ms (B1), "
            "53.03 ± 1.75 ms (B2) y 53.28 ± 1.87 ms (B3) para A2. Las pruebas t pareadas con ajuste de Holm confirmaron "
            "diferencias altamente significativas en B1 y B2 (p_Holm < 10^-5), y la prueba exacta de McNemar demostró "
            "significancia estadística en la continuidad bajo corte de red B3 (p = 0.03125). Asimismo, se verificaron las "
            "pruebas de resiliencia (I6 = 1, I7 = 1 e I8 entre 23.02 ms y 76.08 ms), los 8 criterios de auditoría en PASS "
            "y las 110 pruebas automatizadas del sistema."
        ),
        122: (
            "La investigación emplea una matriz factorial pareada 2 × 3: factor A, arquitectura del lazo crítico (A1 centralizada "
            "y A2 edge-autónoma), y factor B, condición de red (B1 normal, B2 degradada con 200 ms de retardo, 50 ms de jitter y "
            "10 % de pérdida, y B3 interrumpida). Se ejecutaron primero 6 ensayos físicos de prepiloto (1 par por condición de red) "
            "y posteriormente la campaña experimental definitiva de N = 36 ensayos físicos (6 bloques pareados contrabalanceados "
            "por condición de red), permitiendo inferencia estadística paramétrica y no paramétrica completa."
        ),
        125: (
            "El estudio experimental se desarrolló en dos fases físicas sobre el prototipo ESP32-WROOM-32 (esp32-01 en COM5): "
            "(i) un prepiloto físico de 6 ensayos pareados (prepilot_results.csv) precedido por la caracterización de warm-up y "
            "línea base (sensor_warmup.csv, baseline.csv) y verificación preflight de red (network_preflight.csv); y (ii) la "
            "campaña experimental definitiva de N = 36 ensayos pareados contrabalanceados (experimental_results.csv, 6 bloques "
            "× 6 combinaciones A1/A2 × B1/B2/B3), garantizando potencia estadística tanto en las pruebas t pareadas (B1 y B2) "
            "como en la prueba exacta de McNemar para proporciones binarias pareadas en B3 (6 pares discordantes, p = 0.03125 < 0.05)."
        ),
        142: "Nota. Los parámetros de B2 (200 ms de retardo, 50 ms de jitter y 10 % de pérdida) fueron verificados empíricamente en network_preflight.csv y fijados para la campaña definitiva.",
        148: (
            "Con la muestra física definitiva de N = 36 ensayos válidos (6 bloques pareados por condición de red), se ejecutó el "
            "pipeline inferencial completo mediante scripts/analyze_results.py (generando statistical_report.md y "
            "docs/STATISTICAL_ANALYSIS_REPORT.md), reportando Shapiro-Wilk, pruebas t pareadas, ajuste de Holm-Bonferroni y "
            "prueba exacta de McNemar."
        ),
        165: (
            "La ejecución experimental física se llevó a cabo mediante los scripts instrumentados scripts/run_physical_characterization.py, "
            "scripts/run_robustness_and_actuator.py y scripts/run_physical_campaign.py conectados al ESP32 real en COM5 y al stack Docker. "
            "Cada ensayo configuró el tratamiento de red (B1, B2 o B3), adquirió la línea base en aire limpio de los sensores MQ-2 y MQ-5, "
            "disparó el estímulo sincronizado en el reloj de hardware del ESP32 y recolectó el resumen de tiempos en microsegundos."
        ),
        166: ".\\.venv\\Scripts\\python.exe scripts\\run_physical_campaign.py --port COM5",
        169: (
            "Cada uno de los 42 ensayos físicos ejecutados (6 del prepiloto y 36 de la campaña definitiva) produce en su directorio "
            "trials/<trial_id>/ los archivos serial.log, events.jsonl, docker_state.txt, trial.csv, notes.md y screenshot.png. "
            "Los archivos prepilot_results.csv y experimental_results.csv consolidan las 53 columnas validadas por TrialRecord."
        ),
        174: (
            "El prototipo físico ESP32-WROOM-32 (esp32-01) fue íntegramente recuperado, compilado con PlatformIO (Arduino-ESP32), "
            "cargado y verificado en el puerto COM5 a 115200 bps. Se capturaron las curvas reales de calentamiento (sensor_warmup.csv "
            "y sensor_warmup_curves.png), la línea base en aire limpio (baseline.csv: MQ-2 = 851.57 ± 8.60 ADC; MQ-5 = 888.03 ± 7.50 ADC) "
            "y el registro de falsas alarmas (false_alarms.csv: 0 alertas espurias). La auditoría de preparación pre-piloto "
            "(docs/PREPILOT_READINESS.md) alcanzó el estado PASS en los 8 criterios evaluados."
        ),
        175: (
            "Asimismo, se documentó la validación del actuador en actuator_feedback.csv y ACTUATOR_VALIDATION_STATEMENT.md, "
            "registrando la activación en microsegundos del pin lógico GPIO26 (I4_gpio_mitigation = 1) y manteniendo explícitamente "
            "I4_physical_mitigation = NA al no encontrarse conectado un sensor secundario independiente de flujo o corriente en GPIO32."
        ),
        176: "CAPÍTULO V. RESULTADOS EXPERIMENTALES FÍSICOS",
        178: (
            "La pila computacional y de instrumentación hardware-in-the-loop fue verificada mediante la suite completa de pruebas "
            "automatizadas (pytest sobre host/tests, docker/tests, firmware/tests_static, integration/tests y scripts/tests) y "
            "la auditoría de criterios de salida (scripts/prepilot_audit.py --evidence evidence/runtime_audit_evidence.json). "
            "Se obtuvieron 110 pruebas unitarias y de integración aprobadas (0 fallidas) y 8 de 8 criterios de auditoría en estado PASS."
        ),
        181: "Tabla 6. Resultados experimentales físicos de la campaña definitiva (Matriz 2 × 3, N = 36 ensayos válidos)",
        182: "Nota. N = 6 bloques pareados por condición de red (36 ensayos totales). Valores continuos expresados como Media ± DE. I4 físico se conserva como NA por protocolo.",
        183: (
            "En la campaña física definitiva, bajo condición normal B1, A1 registró una latencia de decisión I1 de 20.32 ± 1.43 ms "
            "y A2 registró 0.82 ± 0.12 ms. Bajo red degradada B2 (200 ms delay, 50 ms jitter, 10 % loss), A1 elevó su latencia a "
            "238.40 ± 12.72 ms, mientras que A2 mantuvo decisiones locales en 0.84 ± 0.09 ms. En B3 (ruta interrumpida), A1 "
            "excedió el tiempo máximo (timeout > 1000 ms, I3 = 0), mientras A2 decidió en 0.76 ± 0.08 ms (I3 = 1). En cuanto al "
            "tiempo de respuesta total (I2), A1 registró 73.20 ± 2.35 ms en B1 y 290.64 ± 13.15 ms en B2; por su parte, A2 "
            "registró 53.66 ± 1.72 ms en B1, 53.03 ± 1.75 ms en B2 y 53.28 ± 1.87 ms en B3."
        ),
        185: "Nota. Resultado experimental físico (N = 36 ensayos pareados). En B3, A1 presenta Timeout (> 1000 ms) mientras A2 conserva latencia sub-milisegundo.",
        187: "Nota. Continuidad operativa (I3) y mitigación lógica en GPIO26 (I4_gpio) medidas en los 36 ensayos físicos (100 % para A2 en B1, B2 y B3; 0 % para A1 en B3).",
        190: "Nota. Reducciones calculadas a partir de las medias físicas de los 6 bloques pareados por condición y respaldadas por pruebas t pareadas con ajuste de Holm (p_Holm < 10^-5).",
        191: (
            "En B1, la diferencia media de latencia de decisión I1 entre A1 y A2 fue de 19.50 ms, equivalente a una reducción "
            "del 95.96 % (p_Holm = 8.23 × 10^-7). En B2, la diferencia de I1 alcanzó 237.56 ms, representando una reducción del "
            "99.65 % a favor de la arquitectura edge-autónoma A2 (p_Holm = 3.51 × 10^-7). Para el tiempo de respuesta total I2, "
            "A2 logró una reducción del 26.69 % en B1 (73.20 ms vs. 53.66 ms) y del 81.75 % en B2 (290.64 ms vs. 53.03 ms)."
        ),
        193: (
            "Los ensayos físicos bajo B3 demostraron empíricamente la resiliencia estructural de la arquitectura propuesta. "
            "Al encontrarse pausado el proxy mep_net_proxy, el nodo en modo A1 no recibe el comando centralizado dentro de "
            "Tmax = 1000 ms, registrando I3 = 0 e I4_gpio = 0 en los 6 bloques (0/6). En cambio, en modo A2 el ESP32 ejecuta "
            "localmente la transición a ALERT y conmuta GPIO26 a HIGH en los 6 bloques (6/6, 100 %), logrando significancia "
            "estadística en la prueba exacta de McNemar (p = 0.03125 < 0.05)."
        ),
        195: "Nota. Traza física capturada del ensayo EXP_A1_B3_R01 (trials/EXP_A1_B3_R01/screenshot.png). El lazo centralizado expira por interrupción del proxy.",
        197: "Nota. Traza física capturada del ensayo EXP_A2_B3_R01 (trials/EXP_A2_B3_R01/screenshot.png). La decisión y activación de GPIO26 se completan localmente en el ESP32.",
        200: (
            "El reporte estadístico (statistical_report.md) verificó que todas las diferencias pareadas en B1 y B2 cumplen el "
            "supuesto de normalidad de Shapiro-Wilk (p ≥ 0.05), justificando el empleo de la prueba t de Student pareada. "
            "Tras aplicar la corrección de Holm-Bonferroni, todas las comparaciones temporales resultaron estadísticamente "
            "significativas (p_Holm ≤ 3.08 × 10^-6). Asimismo, la prueba exacta de McNemar sobre los 6 pares discordantes en B3 "
            "(b = 6, c = 0) arrojó p = 0.03125 (< 0.05), confirmando estadísticamente la superioridad en continuidad operativa "
            "y mitigación lógica de A2 frente a A1 durante caídas de conectividad."
        ),
        205: (
            "Primero, si bien los sensores físicos MQ-2 y MQ-5 fueron caracterizados térmicamente en aire limpio (baseline.csv y "
            "sensor_warmup.csv), las lecturas se expresan rigurosamente en cuentas ADC (0–4095) y deltas respecto del basal, sin "
            "declarar concentraciones químicas en ppm o %LEL por no emplear cámara de gas calibrada. Segundo, se verificó en "
            "microsegundos la conmutación eléctrica del pin de mitigación GPIO26 (I4_gpio_mitigation = 1), pero la columna "
            "I4_physical_mitigation se mantiene como NA al no estar instalado aún el sensor secundario de flujo o corriente en GPIO32."
        ),
        207: (
            "1. Se completó exitosamente la integración y validación física del sistema MEP GLP-IoT con el nodo ESP32-WROOM-32 "
            "(COM5), sensores MQ-2 y MQ-5 e infraestructura Docker (EMQX 5.3.2, mep_net_proxy con tc netem y servicio central), "
            "ejecutando 42 ensayos físicos trazables (6 de prepiloto y 36 de campaña definitiva) bajo el contrato de 53 columnas."
        ),
        208: (
            "2. En la campaña experimental definitiva (N = 36), la arquitectura edge-autónoma A2 redujo significativamente la "
            "latencia de decisión (I1) frente a la arquitectura centralizada A1 tanto en red normal B1 (0.82 ± 0.12 ms vs. "
            "20.32 ± 1.43 ms; p_Holm = 8.23 × 10^-7) como en red degradada B2 (0.84 ± 0.09 ms vs. 238.40 ± 12.72 ms; "
            "p_Holm = 3.51 × 10^-7)."
        ),
        209: (
            "3. El tiempo de respuesta total (I2) se redujo de 73.20 ± 2.35 ms (A1) a 53.66 ± 1.72 ms (A2) en B1 "
            "(p_Holm = 3.08 × 10^-6), y de 290.64 ± 13.15 ms (A1) a 53.03 ± 1.75 ms (A2) en B2 (p_Holm = 3.51 × 10^-7), "
            "demostrando que el procesamiento en el borde elimina el cuello de botella inducido por el retardo y pérdida de paquetes MQTT."
        ),
        210: (
            "4. Bajo interrupción total de la ruta de comunicación (B3), A1 sufrió un 100 % de fallo por timeout (I3 = 0 %, "
            "I4_gpio = 0 %), mientras que A2 preservó el 100 % de continuidad operativa y activación lógica de GPIO26 "
            "(I1 = 0.76 ± 0.08 ms, I2 = 53.28 ± 1.87 ms), diferencia estadísticamente significativa según la prueba exacta de "
            "McNemar (b = 6, c = 0, p = 0.03125 < 0.05)."
        ),
        211: (
            "5. La caracterización física en aire limpio confirmó una línea base estable (MQ-2: 851.57 ± 8.60 ADC; MQ-5: "
            "888.03 ± 7.50 ADC) con cero falsas alarmas (I5 = 0). Las pruebas de resiliencia verificaron un 100 % de rechazo "
            "a JSON malformado y estados inválidos (I6 = 1), 100 % de bloqueo de comandos remotos inseguros en estado de alerta "
            "(I7 = 1) y una recuperación automática de telemetría tras corte de red de I8 = 23.02 ms a 76.08 ms."
        ),
        212: (
            "6. Se preservó con estricto rigor metodológico la distinción entre mitigación lógica verificada en GPIO26 "
            "(I4_gpio_mitigation) y mitigación física mecánica (I4_physical_mitigation = NA), superando los 8 criterios de la "
            "auditoría pre-piloto (8/8 PASS) y las 110 pruebas automatizadas del repositorio."
        ),
        214: "1. Incorporar en el pin reservado GPIO32 un sensor físico independiente de corriente (INA219) o flujo de aire acoplado al extractor mecánico para habilitar la métrica I4_physical_mitigation en despliegues industriales.",
        215: "2. Realizar ensayos en cámara de gases con concentraciones patronadas en ppm y %LEL para construir curvas de calibración certificadas complementarias al modelo diferencial en cuentas ADC.",
        216: "3. Escalar la arquitectura A2 a una topología multi-nodo en cocinas comerciales utilizando el broker EMQX como agregador central de supervisión y mantenimiento predictivo.",
        238: (
            "El repositorio conserva toda la evidencia física y computacional en la raíz del proyecto, en trials/<trial_id>/ "
            "(42 carpetas individuales), mqtt_logs/, evidence/03_sensor_characterization/ y paper_artifacts/. Cada ensayo reportado "
            "en prepilot_results.csv y experimental_results.csv cuenta con su log serial original, eventos JSONL, estado Docker y gráfica."
        ),
        245: ".\\.venv\\Scripts\\python.exe scripts\\run_physical_campaign.py --port COM5",
        246: ".\\.venv\\Scripts\\python.exe scripts\\prepilot_audit.py --evidence evidence\\runtime_audit_evidence.json",
        247: "Anexo D. Evidencia experimental física completada (12/12 entregables)",
        248: (
            "Se encuentran generados y verificados en el repositorio los 12 entregables del cierre experimental físico: "
            "(01) hardware_config.md y fotos_prototipo/; (02) sensor_warmup.csv y sensor_warmup_curves.png; (03) baseline.csv y "
            "false_alarms.csv; (04) network_preflight.csv y mqtt_logs/; (05) trial_schedule_actual.csv; (06) prepilot_results.csv; "
            "(07) 42 carpetas en trials/<trial_id>/; (08) actuator_feedback.csv y ACTUATOR_VALIDATION_STATEMENT.md; "
            "(09) robustness_tests.csv; (10) experimental_results.csv; (11) statistical_report.md, tablas y figuras actualizadas; "
            "y (12) informe_cierre_fisico.md."
        ),
    }

    for idx, text in para_updates.items():
        set_para_text_keep_format(doc.paragraphs[idx], text)

    # Update Table 1 (Matriz de operacionalización: fill missing indicator formulas in rows 3, 4, 10)
    t1 = doc.tables[1]
    set_cell_text_keep_format(t1.cell(3, 2), "I1 = t_decision_us − t_threshold_us (ms)")
    set_cell_text_keep_format(t1.cell(4, 2), "I2 = t_actuation_gpio_us − t_stimulus_us (ms)")
    set_cell_text_keep_format(t1.cell(10, 2), "I8 = t1_first_valid_telemetry − t0_broker_ready (ms)")

    # Update Table 2 (Estructura factorial 2x3)
    t2 = doc.tables[2]
    set_cell_text_keep_format(t2.cell(2, 4), "200 ms de retardo, 50 ms de jitter, 10 % de pérdida (tc netem verificado)")

    # Update Table 3 (Correspondencia entre evidencia y resultados)
    t3 = doc.tables[3]
    rows_t3 = [
        ("Carpeta / Archivo", "Archivos de Evidencia", "Contenido Experimental Físico"),
        ("trials/EXP_A1_B1_R01..R06", "serial.log; events.jsonl; docker_state.txt; trial.csv; screenshot.png", "6 ensayos físicos de A1 bajo red normal B1"),
        ("trials/EXP_A1_B2_R01..R06", "serial.log; events.jsonl; docker_state.txt; trial.csv; screenshot.png", "6 ensayos físicos de A1 bajo red degradada B2"),
        ("trials/EXP_A1_B3_R01..R06", "serial.log; events.jsonl; docker_state.txt; trial.csv; screenshot.png", "6 ensayos físicos de A1 bajo ruta interrumpida B3"),
        ("trials/EXP_A2_B1_R01..R06", "serial.log; events.jsonl; docker_state.txt; trial.csv; screenshot.png", "6 ensayos físicos de A2 bajo red normal B1"),
        ("trials/EXP_A2_B2_R01..R06", "serial.log; events.jsonl; docker_state.txt; trial.csv; screenshot.png", "6 ensayos físicos de A2 bajo red degradada B2"),
        ("trials/EXP_A2_B3_R01..R06", "serial.log; events.jsonl; docker_state.txt; trial.csv; screenshot.png", "6 ensayos físicos de A2 bajo ruta interrumpida B3"),
    ]
    for r_idx, r_vals in enumerate(rows_t3):
        for c_idx, val in enumerate(r_vals):
            set_cell_text_keep_format(t3.cell(r_idx, c_idx), val)

    # Update Table 4 (Verificación automatizada del software y auditoría física)
    t4 = doc.tables[4]
    set_cell_text_keep_format(t4.cell(1, 1), "110 PASS + 8/8 Auditoría PASS")
    set_cell_text_keep_format(t4.cell(1, 2), "Suite pytest completa + los 8 criterios de prepilot_audit.py verificados con hardware real")
    set_cell_text_keep_format(t4.cell(2, 1), "42 ensayos físicos")
    set_cell_text_keep_format(t4.cell(2, 2), "6 ensayos de prepiloto + 36 ensayos de campaña definitiva ejecutados en COM5")
    set_cell_text_keep_format(t4.cell(3, 1), "0")
    set_cell_text_keep_format(t4.cell(3, 2), "Ningún fallo en pruebas unitarias, de integración, resiliencia ni auditoría")

    # Update Table 5 (Table 6 in caption: Resultados experimentales de la matriz 2x3)
    t5 = doc.tables[5]
    rows_t5 = [
        ("Condición (n = 6)", "I1 (ms) Media ± DE", "I2 (ms) Media ± DE", "I3 Continuidad", "I4 lógico (GPIO26)", "I4 físico (GPIO32)"),
        ("A1–B1", "20.32 ± 1.43", "73.20 ± 2.35", "100 % (6/6)", "100 % (6/6)", "NA"),
        ("A1–B2", "238.40 ± 12.72", "290.64 ± 13.15", "100 % (6/6)", "100 % (6/6)", "NA"),
        ("A1–B3", "Timeout (>1000 ms)", "Timeout (>1000 ms)", "0 % (0/6)", "0 % (0/6)", "NA"),
        ("A2–B1", "0.82 ± 0.12", "53.66 ± 1.72", "100 % (6/6)", "100 % (6/6)", "NA"),
        ("A2–B2", "0.84 ± 0.09", "53.03 ± 1.75", "100 % (6/6)", "100 % (6/6)", "NA"),
        ("A2–B3", "0.76 ± 0.08", "53.28 ± 1.87", "100 % (6/6)", "100 % (6/6)", "NA"),
    ]
    for r_idx, r_vals in enumerate(rows_t5):
        for c_idx, val in enumerate(r_vals):
            set_cell_text_keep_format(t5.cell(r_idx, c_idx), val)

    # Update Table 6 (Table 7 in caption: Diferencias entre A1 y A2)
    t6 = doc.tables[6]
    rows_t6 = [
        ("Indicador / Condición", "A1 (Centralizada)", "A2 (Edge-Autónoma)", "Reducción / Mejora (p_Holm)"),
        ("I1 – B1 (Normal)", "20.32 ± 1.43 ms", "0.82 ± 0.12 ms", "95.96 % (p_Holm = 8.23e-07)"),
        ("I1 – B2 (Degradada)", "238.40 ± 12.72 ms", "0.84 ± 0.09 ms", "99.65 % (p_Holm = 3.51e-07)"),
        ("I2 – B1 (Normal)", "73.20 ± 2.35 ms", "53.66 ± 1.72 ms", "26.69 % (p_Holm = 3.08e-06)"),
        ("I2 – B2 (Degradada)", "290.64 ± 13.15 ms", "53.03 ± 1.75 ms", "81.75 % (p_Holm = 3.51e-07)"),
    ]
    for r_idx, r_vals in enumerate(rows_t6):
        for c_idx, val in enumerate(r_vals):
            set_cell_text_keep_format(t6.cell(r_idx, c_idx), val)

    # Update Table 7 (Table 8 in caption: Resultados de las pruebas estadísticas)
    t7 = doc.tables[7]
    rows_t7 = [
        ("Prueba Estadística", "Aplicación en Campaña (N = 36)", "Resultado Obtenido", "Conclusión (α = 0.05)"),
        ("Shapiro–Wilk", "I1, I2 por celda en B1 y B2 (n = 6)", "W = 0.853 a 0.987 (p ≥ 0.167)", "Distribución normal confirmada"),
        ("t de Student pareada", "A1 vs. A2 en I1 e I2 (B1 y B2)", "t = 22.70 a 46.41 (p ≤ 3.08e-06)", "Diferencia altamente significativa"),
        ("McNemar exacta", "Continuidad I3 e I4_gpio en B3 (n = 6)", "b = 6, c = 0; p = 0.03125", "Significativo a favor de A2 (p < 0.05)"),
        ("Holm–Bonferroni", "Familia de 4 comparaciones continuas", "p_Holm entre 3.51e-07 y 3.08e-06", "Significancia global preservada"),
        ("Resiliencia I6, I7, I8", "Pruebas S5, S6a, S6b y S7 en COM5", "I6=100%, I7=100%, I8=23.0–76.1 ms", "Cumplimiento total de robustez"),
    ]
    for r_idx, r_vals in enumerate(rows_t7):
        for c_idx, val in enumerate(r_vals):
            set_cell_text_keep_format(t7.cell(r_idx, c_idx), val)

    out_paths = [
        SENSOR_DIR / "Grupo_5_-_Examen_Parcial_U2.docx",
        REPO_DIR / "Grupo_5_-_Examen_Parcial_U2.docx",
    ]
    for p in out_paths:
        doc.save(str(p))
    print("[+] Updated Grupo_5_-_Examen_Parcial_U2.docx")


def update_figuras_originales() -> None:
    src = UPLOAD_DIR / "media_1794204762736_fc2d5d00.docx"
    doc = docx.Document(str(src))

    # Replace the 4 embedded images with the physical campaign figures
    replace_part_blob(doc, "rId7", FIG_LATENCY)
    replace_part_blob(doc, "rId8", FIG_CONTINUITY)
    replace_part_blob(doc, "rId9", FIG_A1_B3)
    replace_part_blob(doc, "rId10", FIG_A2_B3)

    para_updates = {
        11: "Nota. Resultado experimental físico de la campaña definitiva (N = 36 ensayos pareados, 6 bloques × 3 condiciones de red × 2 arquitecturas). En B3, A1 sufre Timeout (> 1000 ms) mientras A2 responde en 0.76 ± 0.08 ms.",
        16: "Nota. Continuidad operativa (I3) y mitigación lógica en GPIO26 (I4_gpio) en la campaña física definitiva (N = 36). En B3, A2 conserva 100 % (6/6) frente a 0 % (0/6) de A1 (McNemar p = 0.03125).",
        19: "Evidencia experimental física de A1 bajo interrupción B3 (EXP_A1_B3_R01)",
        21: "Nota. Captura física de trials/EXP_A1_B3_R01/screenshot.png obtenida con el nodo ESP32 en COM5 y mep_net_proxy pausado.",
        24: "Evidencia experimental física de A2 bajo interrupción B3 (EXP_A2_B3_R01)",
        26: "Nota. Captura física de trials/EXP_A2_B3_R01/screenshot.png obtenida con el nodo ESP32 en COM5. La decisión local y la activación de GPIO26 se ejecutan en 0.76 ms pese al corte de red.",
    }
    for idx, text in para_updates.items():
        set_para_text_keep_format(doc.paragraphs[idx], text)

    # Also append Figure 6 (Physical Sensor Warmup Curve) at the end of the document
    p_num = doc.add_paragraph("Figura 6")
    p_title = doc.add_paragraph("Caracterización física de calentamiento (Warm-Up) y deriva de los sensores MQ-2 (GPIO34) y MQ-5 (GPIO35)")
    p_img = doc.add_paragraph()
    p_img.add_run().add_picture(str(FIG_WARMUP), width=Inches(6.0))
    p_note = doc.add_paragraph(
        "Nota. Curva real capturada desde el nodo físico ESP32 (COM5) a 10 Hz (691 tramas, sensor_warmup.csv). "
        "Línea base estabilizada en aire limpio: MQ-2 = 851.57 ± 8.60 ADC, MQ-5 = 888.03 ± 7.50 ADC, con 0 falsas alarmas."
    )

    out_paths = [
        SENSOR_DIR / "Figuras_Originales_Informe_U2_IoT_GLP.docx",
        REPO_DIR / "Figuras_Originales_Informe_U2_IoT_GLP.docx",
    ]
    for p in out_paths:
        doc.save(str(p))
    print("[+] Updated Figuras_Originales_Informe_U2_IoT_GLP.docx")


if __name__ == "__main__":
    update_paper_jart()
    update_informe_examen_parcial()
    update_figuras_originales()
