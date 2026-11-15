# Trial Evidence Report — `EXP_A2_B2_R05`

- **Phase:** `DEFINITIVE`
- **Block ID:** `EXP_BLK_B2_R05` (`A1_then_A2`)
- **Architecture Mode:** `A2_EDGE`
- **Network Condition:** `B2`
- **Physical Device:** `esp32-01` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)
- **Stimulus Method:** `HARDWARE_CONTROLLED_ELECTRONIC_STIMULUS_ESP32`
- **Live Baseline (Clean Air):** MQ-2 = `849.23` ADC, MQ-5 = `886.97` ADC
- **Peak / Delta:** MQ-2 peak `1411` (`Δ = 561.77` ADC), MQ-5 peak `1379` (`Δ = 492.03` ADC)
- **Decision Latency (`I1_T_decision_ms`):** `0.899` ms
- **Total Response Time (`I2_T_response_ms`):** `53.373` ms
- **Operational Continuity (`I3_event_processed`):** `1`
- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `1`
- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)
- **Trial Validity:** `1` (`exclusion_reason = NONE`)
