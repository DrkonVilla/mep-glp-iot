# Trial Evidence Report — `EXP_A1_B1_R01`

- **Phase:** `DEFINITIVE`
- **Block ID:** `EXP_BLK_B1_R01` (`A2_then_A1`)
- **Architecture Mode:** `A1_CENTRALIZED`
- **Network Condition:** `B1`
- **Physical Device:** `esp32-01` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)
- **Stimulus Method:** `HARDWARE_CONTROLLED_ELECTRONIC_STIMULUS_ESP32`
- **Live Baseline (Clean Air):** MQ-2 = `849.4` ADC, MQ-5 = `887.23` ADC
- **Peak / Delta:** MQ-2 peak `1409` (`Δ = 559.6` ADC), MQ-5 peak `1411` (`Δ = 523.77` ADC)
- **Decision Latency (`I1_T_decision_ms`):** `20.14` ms
- **Total Response Time (`I2_T_response_ms`):** `70.777` ms
- **Operational Continuity (`I3_event_processed`):** `1`
- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `1`
- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)
- **Trial Validity:** `1` (`exclusion_reason = NONE`)
