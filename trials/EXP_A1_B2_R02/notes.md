# Trial Evidence Report — `EXP_A1_B2_R02`

- **Phase:** `DEFINITIVE`
- **Block ID:** `EXP_BLK_B2_R02` (`A2_then_A1`)
- **Architecture Mode:** `A1_CENTRALIZED`
- **Network Condition:** `B2`
- **Physical Device:** `esp32-01` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)
- **Stimulus Method:** `HARDWARE_CONTROLLED_ELECTRONIC_STIMULUS_ESP32`
- **Live Baseline (Clean Air):** MQ-2 = `849.27` ADC, MQ-5 = `887.37` ADC
- **Peak / Delta:** MQ-2 peak `1399` (`Δ = 549.73` ADC), MQ-5 peak `1401` (`Δ = 513.63` ADC)
- **Decision Latency (`I1_T_decision_ms`):** `228.416` ms
- **Total Response Time (`I2_T_response_ms`):** `282.055` ms
- **Operational Continuity (`I3_event_processed`):** `1`
- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `1`
- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)
- **Trial Validity:** `1` (`exclusion_reason = NONE`)
