# Trial Evidence Report — `EXP_A1_B2_R05`

- **Phase:** `DEFINITIVE`
- **Block ID:** `EXP_BLK_B2_R05` (`A1_then_A2`)
- **Architecture Mode:** `A1_CENTRALIZED`
- **Network Condition:** `B2`
- **Physical Device:** `esp32-01` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)
- **Stimulus Method:** `HARDWARE_CONTROLLED_ELECTRONIC_STIMULUS_ESP32`
- **Live Baseline (Clean Air):** MQ-2 = `848.57` ADC, MQ-5 = `886.87` ADC
- **Peak / Delta:** MQ-2 peak `1418` (`Δ = 569.43` ADC), MQ-5 peak `1391` (`Δ = 504.13` ADC)
- **Decision Latency (`I1_T_decision_ms`):** `236.693` ms
- **Total Response Time (`I2_T_response_ms`):** `288.753` ms
- **Operational Continuity (`I3_event_processed`):** `1`
- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `1`
- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)
- **Trial Validity:** `1` (`exclusion_reason = NONE`)
