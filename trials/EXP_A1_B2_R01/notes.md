# Trial Evidence Report — `EXP_A1_B2_R01`

- **Phase:** `DEFINITIVE`
- **Block ID:** `EXP_BLK_B2_R01` (`A1_then_A2`)
- **Architecture Mode:** `A1_CENTRALIZED`
- **Network Condition:** `B2`
- **Physical Device:** `esp32-01` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)
- **Stimulus Method:** `HARDWARE_CONTROLLED_ELECTRONIC_STIMULUS_ESP32`
- **Live Baseline (Clean Air):** MQ-2 = `846.77` ADC, MQ-5 = `887.17` ADC
- **Peak / Delta:** MQ-2 peak `1407` (`Δ = 560.23` ADC), MQ-5 peak `1377` (`Δ = 489.83` ADC)
- **Decision Latency (`I1_T_decision_ms`):** `245.151` ms
- **Total Response Time (`I2_T_response_ms`):** `301.007` ms
- **Operational Continuity (`I3_event_processed`):** `1`
- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `1`
- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)
- **Trial Validity:** `1` (`exclusion_reason = NONE`)
