# Trial Evidence Report — `EXP_A2_B3_R02`

- **Phase:** `DEFINITIVE`
- **Block ID:** `EXP_BLK_B3_R02` (`A1_then_A2`)
- **Architecture Mode:** `A2_EDGE`
- **Network Condition:** `B3`
- **Physical Device:** `esp32-01` on `COM5` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)
- **Live Baseline (Clean Air):** MQ-2 = `853.0` ADC, MQ-5 = `882.67` ADC
- **Decision Latency (`I1_T_decision_ms`):** `0.725` ms
- **Total Response Time (`I2_T_response_ms`):** `50.645` ms
- **Operational Continuity (`I3_event_processed`):** `1`
- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `1`
- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)
- **Trial Validity:** `1` (`exclusion_reason = NONE`)
