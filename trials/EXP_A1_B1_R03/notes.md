# Trial Evidence Report — `EXP_A1_B1_R03`

- **Phase:** `DEFINITIVE`
- **Block ID:** `EXP_BLK_B1_R03` (`A2_then_A1`)
- **Architecture Mode:** `A1_CENTRALIZED`
- **Network Condition:** `B1`
- **Physical Device:** `esp32-01` (ESP32-WROOM-32, MQ-2 GPIO34, MQ-5 GPIO35, Actuator GPIO26)
- **Stimulus Method:** `HARDWARE_CONTROLLED_ELECTRONIC_STIMULUS_ESP32`
- **Live Baseline (Clean Air):** MQ-2 = `853.17` ADC, MQ-5 = `888.3` ADC
- **Peak / Delta:** MQ-2 peak `1398` (`Δ = 544.83` ADC), MQ-5 peak `1389` (`Δ = 500.7` ADC)
- **Decision Latency (`I1_T_decision_ms`):** `20.994` ms
- **Total Response Time (`I2_T_response_ms`):** `74.556` ms
- **Operational Continuity (`I3_event_processed`):** `1`
- **Logical Mitigation (`I4_gpio_mitigation` on GPIO26):** `1`
- **Physical Mitigation (`I4_physical_mitigation` on GPIO32):** `NA` (Pending independent airflow/current feedback sensor)
- **Trial Validity:** `1` (`exclusion_reason = NONE`)
