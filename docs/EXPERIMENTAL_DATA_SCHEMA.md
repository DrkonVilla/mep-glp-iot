# MEP GLP-IoT — Esquema Maestro de Datos Experimentales
**Documento Normativo — Entregable 3**
**Proyecto:** Arquitectura IoT edge-autónoma basada en MQTT y virtualización con Docker para detección y mitigación de fugas de GLP  
**Archivo de datos principal:** `experimental_results.csv`  
**Total de campos congelados:** 53 columnas  

---

## 1. Principios Fundamentales del Esquema

1. **Dominio Único de Reloj para Latencias Críticas ($I_1, I_2$):**  
   Todas las marcas temporales que determinan el tiempo de reacción ($t_{stimulus}$, $t_{threshold}$, $t_{decision}$, $t_{actuation\_gpio}$) se miden exclusivamente en microsegundos ($\mu s$) con el temporizador monotónico del hardware (`esp_timer_get_time()`). Nunca se calculan restando marcas de tiempo del host con marcas del microcontrolador.

2. **Diferenciación Estricta de Mitigación ($I_4$):**  
   - `I4_gpio_mitigation` $\in \{0, 1\}$: Verificación lógica del pin de salida GPIO26 = HIGH en microsegundos tras la decisión.
   - `I4_physical_mitigation` = `"NA"`: Permanece explícitamente como "NA" (No Disponible) hasta que se incorpore un sensor físico independiente (tacómetro óptico/corriente/flujo) que confirme de forma externa la rotación del extractor.  
   > *Regla de integridad:* Ningún valor de `GPIO26 = HIGH` se transforma en el paper en «el extractor físico funcionó».

3. **Sin Concentraciones Absolutas No Calibradas (Sin PPM):**  
   Los sensores MQ-2 y MQ-5 operan mediante variaciones de conductividad en semiconductores de $\text{SnO}_2$. Sin cámara cromatográfica de calibración certificada ni control estricto de temperatura/humedad relativa, se prohíbe convertir lecturas a PPM. El sistema utiliza magnitudes directamente medibles:
   - Cuentas crudas de ADC ($0 - 4095$ a 12 bits).
   - Baseline dinámico $b_i = \frac{1}{n} \sum x_k$.
   - Desviación instantánea $\Delta_i = x_i - b_i$.

4. **Inmutabilidad y Auditoría:**  
   Cada ensayo (*trial*) produce una fila completa e indeleble en el dataset CSV, con su `trial_id` unívoco y código de exclusión congelado (`exclusion_reason = "NONE"` para ensayos válidos).

---

## 2. Diccionario de Datos Completo (53 Columnas)

| N° | Columna | Tipo | Unidad / Valores | Descripción |
|:---|:---|:---|:---|:---|
| 1 | `session_id` | String | `P01_SESS_YYYYMMDD` | Identificador de la sesión de trabajo continuo. |
| 2 | `experimental_date` | String | `YYYY-MM-DD` | Fecha de ejecución (ISO 8601). |
| 3 | `trial_id` | String | ej. `P01_A1_B1_R01` | Identificador único estandarizado del ensayo. |
| 4 | `block_id` | String | ej. `BLK01` | Identificador del bloque experimental pareado. |
| 5 | `pair_order` | String | `A1_then_A2` \| `A2_then_A1` | Orden de aleatorización restringida en el par. |
| 6 | `scenario_id` | String | `S0`..`S7` | Identificador del escenario (S1=Alerta, S0=Basal, etc.). |
| 7 | `architecture_mode` | String | `A1_CENTRALIZED` \| `A2_EDGE` | Modo arquitectónico evaluado en el ensayo. |
| 8 | `network_condition` | String | `B1` \| `B2` \| `B3` | Condición de canal de red aplicada. |
| 9 | `device_id` | String | `esp32-01` | Identidad del nodo IoT experimental (físico o modelo simulado). |
| 10 | `stimulus_id` | String | ej. `STIM_CONTROLLED_01` | Identificador del pulso/lote de gas bajo protocolo seguro. |
| 11 | `stimulus_method` | String | `CONTROLLED_STIMULUS` \| `CONTROLLED_STIMULUS_MODEL` | Método de aplicación bajo protocolo de seguridad de laboratorio. |
| 12 | `ground_truth_event` | Entero | `0` \| `1` | Verdad de terreno (1 = gas inyectado, 0 = basal). |
| 13 | `fault_class` | String | `NONE`, `SENSOR_ZERO`, etc. | Tipo de falla inyectada (en pruebas de robustez). |
| 14 | `network_latency_target_ms`| Float | `ms` (ej. 200.0) | Retardo programado en proxy (demostrativo en prepiloto). |
| 15 | `network_jitter_target_ms` | Float | `ms` (ej. 50.0) | Jitter programado en proxy netem. |
| 16 | `network_loss_target_pct` | Float | `%` (ej. 10.0) | Porcentaje de pérdida de paquetes en netem. |
| 17 | `Tmax_ms` | Float | `ms` (ej. 1000.0) | Ventana temporal máxima admisible para mitigación. |
| 18 | `baseline_window_s` | Float | `segundos` (ej. 30.0) | Duración de la ventana de adquisición del baseline. |
| 19 | `mq2_baseline` | Float | Cuentas ADC ($0-4095$) | Media basal del sensor MQ-2 antes del estímulo. |
| 20 | `mq5_baseline` | Float | Cuentas ADC ($0-4095$) | Media basal del sensor MQ-5 antes del estímulo. |
| 21 | `baseline_sd_mq2` | Float | Cuentas ADC | Desviación estándar basal del MQ-2 en la ventana. |
| 22 | `baseline_sd_mq5` | Float | Cuentas ADC | Desviación estándar basal del MQ-5 en la ventana. |
| 23 | `washout_duration_s` | Float | `segundos` | Duración del periodo de venteo previo al ensayo. |
| 24 | `washout_verified` | Entero | `0` \| `1` | 1 si la lectura regresó al umbral basal de reposo. |
| 25 | `mq2_peak_raw` | Float | Cuentas ADC | Lectura analógica máxima observada en MQ-2. |
| 26 | `mq5_peak_raw` | Float | Cuentas ADC | Lectura analógica máxima observada en MQ-5. |
| 27 | `mq2_max_delta` | Float | Cuentas ADC | Máximo $\Delta_{MQ-2} = \text{peak} - \text{baseline}$. |
| 28 | `mq5_max_delta` | Float | Cuentas ADC | Máximo $\Delta_{MQ-5} = \text{peak} - \text{baseline}$. |
| 29 | `t_stimulus_us` | Entero | $\mu s$ (reloj ESP32) | Marca temporal de inyección del estímulo. |
| 30 | `t_threshold_us` | Entero | $\mu s$ (reloj ESP32) | Marca en que $\max(\Delta_2, \Delta_5) \ge 400$. |
| 31 | `t_decision_us` | Entero | $\mu s$ (reloj ESP32) | Marca de emisión/recepción de la decisión de riesgo. |
| 32 | `t_actuation_gpio_us` | Entero | $\mu s$ (reloj ESP32) | Marca de transición física de GPIO26 a nivel ALTO. |
| 33 | `t_actuator_feedback_us` | Entero | $\mu s$ \| vacío | Marca de confirmación por sensor físico auxiliar. |
| 34 | `T_sensor_ms` | Float | `ms` | Tiempo de reacción del sensor: $(t_{thr} - t_{stim})/1000$. |
| 35 | `I1_T_decision_ms` | Float | `ms` | **Indicador I1:** Latencia decisión $(t_{dec} - t_{thr})/1000$. |
| 36 | `T_actuation_ms` | Float | `ms` | Retardo de actuación: $(t_{act} - t_{dec})/1000$. |
| 37 | `I2_T_response_ms` | Float | `ms` | **Indicador I2:** Tiempo total respuesta $(t_{act} - t_{stim})/1000$.|
| 38 | `predicted_state` | String | `NORMAL`, `WARNING`, `ALERT`| Estado clasificado final del sistema. |
| 39 | `I3_event_processed` | Entero | `0` \| `1` | **Indicador I3:** Continuidad operativa del bucle crítico.|
| 40 | `I4_gpio_mitigation` | Entero | `0` \| `1` | **Indicador I4 Lógico:** Mitigación por GPIO activada a tiempo.|
| 41 | `I4_physical_mitigation`| String | `"NA"` | **Indicador I4 Físico:** Permanece NA sin tacómetro/flujo.|
| 42 | `I5_trial_false_alarm` | Entero | `0` \| `1` | **Indicador I5:** Alarma espuria durante condición basal.|
| 43 | `I6_invalid_rejected` | Entero | `0` \| `1` | **Indicador I6:** Rechazo exitoso de payload corrupto/falla.|
| 44 | `I7_unsafe_cmd_rejected`| Entero | `0` \| `1` | **Indicador I7:** Rechazo de comando inseguro en alerta.|
| 45 | `cmd_reject_reason` | String | ej. `ACTIVE_ALERT` | Motivo formal de rechazo del comando peligroso. |
| 46 | `t0_broker_ready_ns` | Entero | `ns` (host clock) | Marca host de restauración de conectividad de red. |
| 47 | `t1_first_valid_telemetry_ns`| Entero| `ns` (host clock) | Marca host del primer mensaje recibido tras restauración.|
| 48 | `I8_T_recovery_ms` | Float | `ms` | **Indicador I8:** Tiempo de recuperación $(t_1 - t_0)/10^6$.|
| 49 | `ambient_temp_c` | Float | `°C` | Temperatura ambiente registrada en laboratorio. |
| 50 | `ambient_rh_pct` | Float | `%` | Humedad relativa registrada en laboratorio. |
| 51 | `trial_valid` | Entero | `0` \| `1` | 1 = Válido para estadística; 0 = Excluido formalmente. |
| 52 | `exclusion_reason` | String | `NONE`, `ERR_01`..`ERR_07` | Código inmutable de exclusión si `trial_valid=0`. |
| 53 | `notes` | String | Texto libre | Observaciones técnicas de la ejecución. |

---

## 3. Códigos de Exclusión Formales (`exclusion_reason`)

- `NONE`: Ensayo válido incluido en el análisis principal.
- `ERR_01_SENSOR_BASELINE_DRIFT`: Deriva basal superior a $\pm 3\sigma$ antes del estímulo.
- `ERR_02_INCOMPLETE_WASHOUT`: Nivel basal no alcanzado antes de iniciar el ensayo.
- `ERR_03_STIMULUS_TIMING_INVALID`: Pulso o disparo de gas fuera de sincronía temporal.
- `ERR_04_LOGGER_CORRUPTION`: Formato serial o trama JSON corrupta e irrecuperable.
- `ERR_05_NETWORK_INJECTION_FAILED`: Fallo al aplicar la regla de retardo/pérdida en el proxy.
- `ERR_06_ESP32_UNEXPECTED_RESET`: Reinicio o pánico de FreeRTOS durante la prueba.
- `ERR_07_ENVIRONMENTAL_OUT_OF_BOUNDS`: Temperatura o humedad ambiente fuera de especificación.
