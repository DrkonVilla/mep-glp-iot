# MEP GLP-IoT — Statistical Analysis Report
Total rows in dataset: 36
Valid trials for analysis (trial_valid=1): 36

## 1. Descriptive Summary by Condition (Architecture x Network)

|                          |   ('I1_T_decision_ms', 'count') |   ('I1_T_decision_ms', 'mean') |   ('I1_T_decision_ms', 'std') |   ('I1_T_decision_ms', 'median') |   ('I2_T_response_ms', 'count') |   ('I2_T_response_ms', 'mean') |   ('I2_T_response_ms', 'std') |   ('I2_T_response_ms', 'median') |   ('I3_event_processed', 'count') |   ('I3_event_processed', 'mean') |   ('I3_event_processed', 'std') |   ('I3_event_processed', 'median') |   ('I4_gpio_mitigation', 'count') |   ('I4_gpio_mitigation', 'mean') |   ('I4_gpio_mitigation', 'std') |   ('I4_gpio_mitigation', 'median') |
|:-------------------------|--------------------------------:|-------------------------------:|------------------------------:|---------------------------------:|--------------------------------:|-------------------------------:|------------------------------:|---------------------------------:|----------------------------------:|---------------------------------:|--------------------------------:|-----------------------------------:|----------------------------------:|---------------------------------:|--------------------------------:|-----------------------------------:|
| ('A1_CENTRALIZED', 'B1') |                               6 |                      20.2608   |                     0.909563  |                          20.2485 |                               6 |                        72.8107 |                       1.71693 |                          72.8155 |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A1_CENTRALIZED', 'B2') |                               6 |                     240.703    |                    12.8262    |                         240.922  |                               6 |                       292.765  |                      12.7406  |                         292.538  |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A1_CENTRALIZED', 'B3') |                               0 |                     nan        |                   nan         |                         nan      |                               0 |                       nan      |                     nan       |                         nan      |                                 6 |                                0 |                               0 |                                  0 |                                 6 |                                0 |                               0 |                                  0 |
| ('A2_EDGE', 'B1')        |                               6 |                       0.825167 |                     0.0916088 |                           0.843  |                               6 |                        54.5713 |                       1.55994 |                          54.8725 |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A2_EDGE', 'B2')        |                               6 |                       0.839833 |                     0.0869124 |                           0.873  |                               6 |                        52.6868 |                       1.49603 |                          52.7525 |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A2_EDGE', 'B3')        |                               6 |                       0.815333 |                     0.0857617 |                           0.777  |                               6 |                        53.3542 |                       2.1921  |                          54.0725 |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |

## 2. Normality Assessment (Shapiro-Wilk Test)

| Variable | Condición | N | W Stat | p-valor | Distribución |
|:---|:---|:---|:---|:---|:---|
| `I1_T_decision_ms` | A1_CENTRALIZED + B1 | 6 | 0.9670 | 8.7182e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A1_CENTRALIZED + B2 | 6 | 0.9459 | 7.0685e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A1_CENTRALIZED + B3 | 0 | N/A | N/A | Muestra insuficiente |
| `I1_T_decision_ms` | A2_EDGE + B1 | 6 | 0.8913 | 3.2492e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A2_EDGE + B2 | 6 | 0.8795 | 2.6669e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A2_EDGE + B3 | 6 | 0.8290 | 1.0547e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A1_CENTRALIZED + B1 | 6 | 0.9111 | 4.4362e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A1_CENTRALIZED + B2 | 6 | 0.9789 | 9.4571e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A1_CENTRALIZED + B3 | 0 | N/A | N/A | Muestra insuficiente |
| `I2_T_response_ms` | A2_EDGE + B1 | 6 | 0.8611 | 1.9306e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A2_EDGE + B2 | 6 | 0.9788 | 9.4552e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A2_EDGE + B3 | 6 | 0.8208 | 8.9693e-02 | Normal ($p \ge 0.05$) |

## 3. Comparative Hypothesis Testing (A1 vs A2)

| Variable | Red | N | Media A1 | Media A2 | Prueba | Estadístico | p-valor crudo | p-valor Holm | Conclusión ($\alpha=0.05$) |
|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|
| `I1_T_decision_ms` | B1 | 6 | 20.26 ms | 0.83 ms | Paired t-test | 53.938 | 4.1424e-08 | 1.6570e-07 | **Significativo** |
| `I2_T_response_ms` | B1 | 6 | 72.81 ms | 54.57 ms | Paired t-test | 26.827 | 1.3457e-06 | 1.3457e-06 | **Significativo** |
| `I1_T_decision_ms` | B2 | 6 | 240.70 ms | 0.84 ms | Paired t-test | 45.568 | 9.6107e-08 | 2.1098e-07 | **Significativo** |
| `I2_T_response_ms` | B2 | 6 | 292.77 ms | 52.69 ms | Paired t-test | 48.511 | 7.0326e-08 | 2.1098e-07 | **Significativo** |

## 4. Continuity & Mitigation Analysis (McNemar Test)

Comparación pareada de variables binarias bajo red interrumpida (B3):

- **Total pares evaluados en B3:** 6
- **Pares discordantes:** A2 disponible pero A1 no ($b=6$); A1 disponible pero A2 no ($c=0$)
- **Prueba exacta de McNemar (Continuidad I3):** $p = 3.1250e-02$
  > [!TIP]
  > **Diferencia estadísticamente significativa en continuidad:** La arquitectura Edge (A2) preserva la continuidad del bucle crítico ante interrupción del canal, mientras A1 sufre pérdida total de disponibilidad.

---
*Reporte generado automáticamente por `scripts/analyze_results.py`.*