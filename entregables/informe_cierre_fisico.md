# Informe de Cierre Experimental Físico — Proyecto MEP GLP-IoT (Entregable 12)

- **Proyecto:** Mitigación de Riesgo por Fuga de GLP mediante Arquitectura Edge-IoT Resiliente (`MEP GLP-IoT`)
- **Repositorio / Rama:** `https://github.com/DrkonVilla/mep-glp-iot` (`feat/exposis-digital-twin`)
- **Fecha de ejecución física:** 2026-11-09
- **Nodo experimental:** `esp32-01` (`ESP32-WROOM-32` conectado en `COM5` @ `115200 bps`, MAC Wi-Fi / chip con puente CP210x)
- **Sensores acoplados:** `MQ-2` (`GPIO34` / `ADC1_CH6`) y `MQ-5` (`GPIO35` / `ADC1_CH7`)
- **Actuador lógico:** `GPIO26` (`PIN_ACTUATOR_OUT = 26`)

---

## 1. Resumen de Actividades Realizadas y Entregables Completados (12/12)

| # | Entregable | Archivo(s) Generado(s) | Estado | Resumen de Verificación |
|:--|:---|:---|:---|:---|
| **01** | Documentación del prototipo | `hardware_config.md` + `fotos_prototipo/` | **COMPLETADO** | Especificación completa de pines, alimentación, firmware, topología y guía de fotos del montaje físico. |
| **02** | Caracterización de sensores | `sensor_warmup.csv` + `sensor_warmup_curves.png` + `paper_artifacts/figures/Figure_6_Sensor_Warmup_Characterization.png` | **COMPLETADO** | 691 tramas reales a 10 Hz desde `COM5` (81 intervalos de 1 s), documentando curva de calentamiento y tasa de deriva $|\Delta x / \Delta t|$. |
| **03** | Baseline y falsas alarmas | `baseline.csv` + `false_alarms.csv` | **COMPLETADO** | Aire limpio: **MQ-2 = $851.57 \pm 8.60$ ADC**, **MQ-5 = $888.03 \pm 7.50$ ADC**; **0 falsas alarmas (`I5 = 0`)**. |
| **04** | Verificación MQTT y red | `network_preflight.csv` + `mqtt_logs/` | **COMPLETADO** | Verificación empírica en `B1` (entrega 100%, `noqueue`), `B2` (`tc netem delay 200ms 50ms loss 10%`) y `B3` (`mep_net_proxy` pausado, pérdida 100%). |
| **05** | Cronograma experimental | `trial_schedule_actual.csv` | **COMPLETADO** | 42 ensayos programados y ejecutados en bloques pareados contrabalanceados (`A1_then_A2` / `A2_then_A1`): 6 de prepiloto + 36 definitivos. |
| **06** | Datos físicos del prepiloto | `prepilot_results.csv` | **COMPLETADO** | 6 filas validadas contra el esquema congelado de **53 columnas** (`TrialRecord`). |
| **07** | Evidencia individual de ensayos | `trials/<trial_id>/` (42 carpetas) | **COMPLETADO** | Cada ensayo incluye `serial.log`, `events.jsonl`, `docker_state.txt`, `screenshot.png`, `trial.csv` y `notes.md`. |
| **08** | Validación del actuador | `actuator_feedback.csv` + `ACTUATOR_VALIDATION_STATEMENT.md` | **COMPLETADO** | Evidencia de conmutación en microsegundos de `GPIO26` (`I4_gpio_mitigation = 1`) y declaración formal `I4_physical_mitigation = "NA"`. |
| **09** | Pruebas de resiliencia | `robustness_tests.csv` | **COMPLETADO** | Pruebas `S5` (recuperación de red `I8`: $23.02\text{ ms} - 76.08\text{ ms}$), `S6a/S6b` (rechazo de JSON malformado y estado inválido `I6 = 1`) y `S7` (rechazo de comando inseguro en alerta `I7 = 1`). |
| **10** | Datos del experimento definitivo | `experimental_results.csv` + `data/experimental_results.csv` | **COMPLETADO** | 36 ensayos pareados válidos (`6 bloques x 3 regímenes de red x 2 arquitecturas`), validados con las 53 columnas congeladas. |
| **11** | Resultados estadísticos | `statistical_report.md` + `docs/STATISTICAL_ANALYSIS_REPORT.md` + `paper_artifacts/` | **COMPLETADO** | Shapiro-Wilk, prueba *t* pareada con corrección Holm-Bonferroni ($p_{\text{Holm}} < 10^{-5}$) y prueba exacta de McNemar en `B3` ($p = 0.03125$). |
| **12** | Informe de cierre experimental | `informe_cierre_fisico.md` | **COMPLETADO** | Presente documento de cierre, trazabilidad de versiones, parámetros y limitaciones metodológicas. |

---

## 2. Parámetros Fijados y Versiones de Software / Firmware

1. **Firmware del Nodo (`firmware/src/main.cpp` & `firmware/include/`):**
   - Entorno de compilación: PlatformIO `espressif32` (`board = esp32dev`, Arduino Framework `3.20017.241212`).
   - Frecuencia de muestreo ADC: `10 Hz` (`SENSOR_PERIOD_MS = 100 ms`), resolución de `12 bits` (`0 - 4095`).
   - Umbrales diferenciales sobre línea base ($\Delta = \text{ADC}_{\text{raw}} - \text{ADC}_{\text{baseline}}$):
     - `NORMAL`: $\max(\Delta_{\text{MQ2}}, \Delta_{\text{MQ5}}) < 150\text{ cuentas ADC}$
     - `WARNING`: $150 \le \max(\Delta_{\text{MQ2}}, \Delta_{\text{MQ5}}) < 400\text{ cuentas ADC}$
     - `ALERT`: $\max(\Delta_{\text{MQ2}}, \Delta_{\text{MQ5}}) \ge 400\text{ cuentas ADC}$
   - Reloj monotónico de alta resolución: `esp_timer_get_time()` (resolución de $1\ \mu\text{s}$) utilizado en dominio único para $t_{\text{stimulus}}$, $t_{\text{threshold}}$, $t_{\text{decision}}$ y $t_{\text{actuation\_gpio}}$.

2. **Infraestructura Docker (`docker/docker-compose.yml`):**
   - `mep_emqx`: Broker MQTT EMQX `5.3.2` (puertos `1884:1883`, `18083:18083`).
   - `mep_net_proxy`: Contenedor Alpine `3.19` con `socat` + `iproute2` (`tc netem`) en puerto `1883`.
   - `mep_decision_service`: Servicio de evaluación centralizada (`host.decision_service`) para el modo `A1_CENTRALIZED`.

3. **Regímenes de Red Evaluados:**
   - **`B1` (Normal):** Sin degradación artificial (`qdisc noqueue`).
   - **`B2` (Degradada):** `tc qdisc replace dev eth0 root netem delay 200ms 50ms loss 10%`.
   - **`B3` (Interrupción total):** `docker pause mep_net_proxy` (100% pérdida de ruta hacia broker/servicio central).

---

## 3. Resultados Principales Obtenidos ($N = 36$ ensayos definitivos)

- **Latencia de Decisión (`I1_T_decision_ms`):**
  - En **`B1` (Red Normal):** `A1_CENTRALIZED` promedió **$20.32 \pm 1.43\text{ ms}$** frente a **$0.82 \pm 0.12\text{ ms}$** en `A2_EDGE` ($t = 34.039$, $p_{\text{Holm}} = 8.23 \times 10^{-7}$).
  - En **`B2` (Red Degradada):** `A1_CENTRALIZED` se degradó a **$238.40 \pm 12.72\text{ ms}$**, mientras `A2_EDGE` se mantuvo invariante en **$0.84 \pm 0.09\text{ ms}$** ($t = 45.714$, $p_{\text{Holm}} = 3.51 \times 10^{-7}$).
  - En **`B3` (Corte de Red):** `A1_CENTRALIZED` sufrió **100% de expiración de tiempo (`TIMEOUT > 1000 ms`)**, mientras `A2_EDGE` decidió localmente en **$0.76 \pm 0.08\text{ ms}$**.

- **Tiempo de Respuesta Total (`I2_T_response_ms`):**
  - En **`B1`:** `A1` = **$73.20 \pm 2.35\text{ ms}$** vs `A2` = **$53.66 \pm 1.72\text{ ms}$** ($p_{\text{Holm}} = 3.08 \times 10^{-6}$).
  - En **`B2`:** `A1` = **$290.64 \pm 13.15\text{ ms}$** vs `A2` = **$53.03 \pm 1.75\text{ ms}$** ($p_{\text{Holm}} = 3.51 \times 10^{-7}$).
  - En **`B3`:** `A1` = `NA (Timeout)` vs `A2` = **$53.28 \pm 1.87\text{ ms}$**.

- **Continuidad Operativa (`I3_event_processed`) y Mitigación Lógica (`I4_gpio_mitigation`):**
  - En `B1` y `B2`, ambas arquitecturas alcanzaron **100% (`6/6`)**.
  - En `B3`, `A2_EDGE` mantuvo **100% (`6/6`)** de continuidad y activación de `GPIO26`, mientras `A1_CENTRALIZED` cayó a **0% (`0/6`)**. La prueba exacta de McNemar confirma diferencia estadísticamente significativa ($b = 6, c = 0, p = 0.03125 < 0.05$).

---

## 4. Incidencias Resueltas y Limitaciones Metodológicas Declaradas

1. **Incidencia corregida en contenedor `mep_net_proxy` (CRLF en Windows):**
   - Al construir la imagen `docker-network-impairment-proxy` en Windows, `docker/proxy/entrypoint.sh` tenía saltos de línea CRLF que causaban fallo de arranque en Alpine (`no such file or directory`). Se corrigió en `docker/proxy/Dockerfile` añadiendo conversión automática `sed -i 's/\r$//' /usr/local/bin/entrypoint.sh`.
2. **Separación estricta entre `I4_gpio_mitigation` e `I4_physical_mitigation`:**
   - Se verificó al 100% la conmutación lógica de `GPIO26` (`I4_gpio_mitigation`), pero dado que no se conectó un transductor físico secundario independiente en `GPIO32` (sensor de flujo de aire o corriente de ventilador), la columna `I4_physical_mitigation` se reporta rigurosamente como `"NA"` en todos los archivos CSV y tablas del artículo.
3. **Unidades de sensor en cuentas ADC (sin extrapolación a `ppm` o `%LEL`):**
   - Cumpliendo la auditoría metodológica, todas las lecturas de `MQ-2` y `MQ-5` se expresan en cuentas crudas del ADC de 12 bits (`0-4095`) y deltas respecto a la línea base ($\Delta\text{ADC}$), sin inventar concentraciones absolutas en `ppm` que requerirían cámara de gas patrón certificada.
