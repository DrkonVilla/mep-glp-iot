# Trial Evidence Report — `EXP_A1_B1_R06`

- **Phase:** `DEFINITIVE`
- **Block ID:** `EXP_BLK_B1_R06` (`A1_then_A2`)
- **Architecture Mode:** `A1_CENTRALIZED`
- **Network Condition:** `B1`
- **Physical Device:** `esp32-01` on `COM5` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)
- **Live Baseline (Clean Air):** MQ-2 = `548.5` ADC, MQ-5 = `673.0` ADC
- **Decision Latency (`I1_T_decision_ms`):** `19.48` ms
- **Total Response Time (`I2_T_response_ms`):** `70.08` ms
- **Operational Continuity (`I3_event_processed`):** `1`
- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `1`
- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)
- **Trial Validity:** `1` (`exclusion_reason = NONE`)
