# Trial Evidence Report — `PP_A1_B3_R01`

- **Phase:** `PREPILOT`
- **Block ID:** `PP_BLK_B3_R01` (`A1_then_A2`)
- **Architecture Mode:** `A1_CENTRALIZED`
- **Network Condition:** `B3`
- **Physical Device:** `esp32-01` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)
- **Stimulus Method:** `HARDWARE_CONTROLLED_ELECTRONIC_STIMULUS_ESP32`
- **Live Baseline (Clean Air):** MQ-2 = `846.93` ADC, MQ-5 = `886.57` ADC
- **Peak / Delta:** MQ-2 peak `1418` (`Δ = 571.07` ADC), MQ-5 peak `1389` (`Δ = 502.43` ADC)
- **Decision Latency (`I1_T_decision_ms`):** `TIMEOUT (>1000 ms)` ms
- **Total Response Time (`I2_T_response_ms`):** `TIMEOUT (>1000 ms)` ms
- **Operational Continuity (`I3_event_processed`):** `0`
- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `0`
- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)
- **Trial Validity:** `1` (`exclusion_reason = NONE`)
