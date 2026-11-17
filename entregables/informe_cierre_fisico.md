# Informe de Cierre Experimental Físico — Proyecto MEP GLP-IoT (Entregable 12)

- **Proyecto:** Mitigación de Riesgo por Fuga de GLP mediante Arquitectura Edge-IoT Resiliente (`MEP GLP-IoT`)
- **Repositorio / Rama:** `https://github.com/DrkonVilla/mep-glp-iot` (`feat/exposis-digital-twin`)
- **Fecha de ejecución física en vivo:** 2026-11-17
- **Nodo experimental:** `esp32-01` (`ESP32-WROOM-32` conectado en `COM5` @ `115200 bps`, enlace Wi-Fi hacia `192.168.1.34:1883`)
- **Sensores acoplados:** `MQ-2` (`GPIO34` / `ADC1_CH6`) y `MQ-5` (`GPIO35` / `ADC1_CH7`)
- **Actuador lógico:** `GPIO26` (`PIN_MITIGATION_FAN = 26`)

---

## 1. Resumen de Actividades Realizadas y Entregables Completados (12/12)

| # | Entregable | Archivo(s) Generado(s) | Estado | Resumen de Verificación |
|:--|:--|:--|:--|:--|
| **01** | Documentación del prototipo | `hardware_config.md` + `fotos_prototipo/` | **COMPLETADO** | Especificación completa de pines, alimentación, firmware, topología y guía de fotos del montaje físico (fotografías reales del montaje por adjuntar según guía). |
| **02** | Caracterización de sensores | `sensor_warmup.csv` + `sensor_warmup_curves.png` + `paper_artifacts/figures/Figure_6_Sensor_Warmup_Characterization.png` | **COMPLETADO** | 769 tramas reales en vivo a 10 Hz desde `COM5` (91 intervalos de 1 s), documentando estabilización térmica y deriva OLS final de `11.18` y `4.13 ADC/min` (`stabilized = 1`). |
| **03** | Baseline y falsas alarmas | `baseline.csv` + `false_alarms.csv` | **COMPLETADO** | Aire limpio en vivo (`n = 343`): **MQ-2 = $768.92 \pm 15.44$ ADC**, **MQ-5 = $834.91 \pm 13.18$ ADC**; **0 falsas alarmas (`I5 = 0`)**. |
| **04** | Verificación MQTT y red | `network_preflight.csv` + `mqtt_logs/` | **COMPLETADO** | Sondas MQTT reales EMQX ↔ Proxy ↔ Wi-Fi ESP32: `B1` (`10/10 = 100%`, RTT `82.93 ± 14.99 ms`), `B2` (`7/10 = 70%`, RTT `1065.35 ± 416.04 ms`), `B3` (`0/5 = 0%`). |
| **05** | Cronograma experimental | `trial_schedule_actual.csv` | **COMPLETADO** | 42 ejecuciones individuales programadas y ejecutadas físicamente: 6 de prepiloto (`3` pares) + 36 definitivas (`18` pares contrabalanceados `A1_then_A2` / `A2_then_A1`). |
| **06** | Datos físicos del prepiloto | `prepilot_results.csv` | **COMPLETADO** | 6 filas reales validadas contra el esquema congelado de **53 columnas** (`TrialRecord`). |
| **07** | Evidencia individual de ensayos | `trials/<trial_id>/` (42 carpetas) | **COMPLETADO** | Cada ensayo incluye `serial.log`, `events.jsonl` con `TRIAL_SUMMARY` real del ESP32, `docker_state.txt`, `screenshot.png`, `trial.csv` y `notes.md`. |
| **08** | Validación del actuador | `actuator_feedback.csv` + `ACTUATOR_VALIDATION_STATEMENT.md` | **COMPLETADO** | Conmutación real en microsegundos de `GPIO26` (`I4_gpio_mitigation = 1`) y declaración formal `I4_physical_mitigation = "NA"`. |
| **09** | Pruebas de resiliencia | `robustness_tests.csv` | **COMPLETADO** | Pruebas físicas en vivo: `S6a` (`MALFORMED_JSON`, `I6 = 1`), `S6b` (`INVALID_TARGET_STATE`, `I6 = 1`), `S7` (`FAN_OFF` en alerta → `ACTIVE_ALERT`, `I7 = 1`) y `S5` (`I8` EMQX: `17.39–106.56 ms`). |
| **10** | Datos del experimento definitivo | `experimental_results.csv` + `data/experimental_results.csv` | **COMPLETADO** | 36 ejecuciones reales válidas (`18` pares contrabalanceados = `6 bloques x 3 regímenes x 2 arquitecturas`), validadas con 53 columnas. |
| **11** | Resultados estadísticos | `statistical_report.md` + `docs/STATISTICAL_ANALYSIS_REPORT.md` + `paper_artifacts/` | **COMPLETADO** | Normalidad Shapiro-Wilk sobre diferencias pareadas ($p \ge 0.105$), prueba *t* pareada con corrección Holm-Bonferroni ($p_{\text{Holm}} \le 0.0105$) y prueba exacta de McNemar en `B3` ($p = 0.03125$). |
| **12** | Informe de cierre experimental | `informe_cierre_fisico.md` | **COMPLETADO** | Presente documento de cierre, trazabilidad 100% real en hardware sin generadores sintéticos ni reenvío serial en `A1`. |

---

## 2. Parámetros Fijados y Arquitectura de Ejecución Real

1. **Firmware del Nodo (`firmware/src/main.cpp` & `firmware/platformio.ini`):**
   - Entorno PlatformIO `espressif32` (`board = esp32dev`, partición `min_spiffs.csv`, FreeRTOS doble núcleo: `mep_sensor` en Núcleo 1 y `mep_comm` en Núcleo 0; `WiFi.setSleep(false)`, `wifiClient.setNoDelay(true)`).
   - Muestreo ADC a `10 Hz` (`100 ms`), sondeo de cola centralizada cada `2 ms`, resolución de `12 bits` (`0 - 4095`).
   - Lazo `A1_CENTRALIZED` ejecutado íntegramente por Wi-Fi → `mep_net_proxy:1883` → `EMQX` → `mep_decision_service` → `EMQX` → `mep_net_proxy:1883` → ESP32 `mqttCallback` → `GPIO26` (sin reenvío de comandos de riesgo por USB).
   - Recuperación limpia entre ensayos (`washout_duration_s = 5.5 s`, equivalente a ≥ 55 muestras en aire limpio con retorno verificado al estado `NORMAL`).

2. **Regímenes de Red Evaluados:**
   - **`B1` (Normal):** Sin degradación artificial (`qdisc noqueue`).
   - **`B2` (Degradada):** `tc qdisc replace dev eth0 root netem delay 200ms 50ms loss 10%`.
   - **`B3` (Interrupción total):** `docker pause mep_net_proxy` (pérdida del 100% hacia EMQX).

---

## 3. Resultados Principales Obtenidos ($N = 36$ ejecuciones en 18 pares contrabalanceados)

- **Latencia de Decisión (`I1_T_decision_ms`):**
  - En **`B1` (Red Normal):** `A1_CENTRALIZED` promedió **$36.21 \pm 7.90\text{ ms}$** frente a **$0.0455 \pm 0.0005\text{ ms}$** (`0.05 ± 0.00 ms`, ~45.5 µs) en `A2_EDGE` ($t = 11.220$, $p_{\text{Holm}} = 2.065 \times 10^{-4}$).
  - En **`B2` (Red Degradada):** `A1_CENTRALIZED` se degradó a **$660.15 \pm 133.93\text{ ms}$**, mientras `A2_EDGE` permaneció invariante en **$0.0455 \pm 0.0005\text{ ms}$** (`0.05 ± 0.00 ms`, $t = 12.073$, $p_{\text{Holm}} = 2.065 \times 10^{-4}$).
  - En **`B3` (Corte de Red):** `A1_CENTRALIZED` sufrió **100% de pérdida de continuidad (`TIMEOUT > 1000 ms`)**, mientras `A2_EDGE` decidió localmente en **$0.0452 \pm 0.0004\text{ ms}$**.

- **Tiempo de Respuesta Total (`I2_T_response_ms`):**
  - En **`B1`:** `A1` = **$90.36 \pm 14.65\text{ ms}$** vs `A2` = **$61.16 \pm 23.21\text{ ms}$** ($t = 3.984$, $p_{\text{Holm}} = 0.01049$).
  - En **`B2`:** `A1` = **$722.85 \pm 120.95\text{ ms}$** vs `A2` = **$71.22 \pm 21.78\text{ ms}$** ($t = 13.972$, $p_{\text{Holm}} = 1.351 \times 10^{-4}$).
  - En **`B3`:** `A1` = `NA (Timeout)` vs `A2` = **$57.98 \pm 17.81\text{ ms}$**.

- **Continuidad Operativa (`I3_event_processed`) y Mitigación Lógica (`I4_gpio_mitigation`):**
  - En `B1` y `B2`, ambas arquitecturas alcanzaron **100% (`6/6`)**.
  - En `B3`, `A2_EDGE` mantuvo **100% (`6/6`)** de continuidad y activación de `GPIO26`, mientras `A1_CENTRALIZED` cayó a **0% (`0/6`)**. La prueba exacta de McNemar confirma diferencia estadísticamente significativa ($b = 6, c = 0, p = 0.03125 < 0.05$).
