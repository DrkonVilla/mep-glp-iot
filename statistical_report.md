# MEP GLP-IoT — Statistical Analysis Report
Total rows in dataset: 36
Valid trials for analysis (trial_valid=1): 36

## 1. Descriptive Summary by Condition (Architecture x Network)

|                          |   ('I1_T_decision_ms', 'count') |   ('I1_T_decision_ms', 'mean') |   ('I1_T_decision_ms', 'std') |   ('I1_T_decision_ms', 'median') |   ('I2_T_response_ms', 'count') |   ('I2_T_response_ms', 'mean') |   ('I2_T_response_ms', 'std') |   ('I2_T_response_ms', 'median') |   ('I3_event_processed', 'count') |   ('I3_event_processed', 'mean') |   ('I3_event_processed', 'std') |   ('I3_event_processed', 'median') |   ('I4_gpio_mitigation', 'count') |   ('I4_gpio_mitigation', 'mean') |   ('I4_gpio_mitigation', 'std') |   ('I4_gpio_mitigation', 'median') |
|:-------------------------|--------------------------------:|-------------------------------:|------------------------------:|---------------------------------:|--------------------------------:|-------------------------------:|------------------------------:|---------------------------------:|----------------------------------:|---------------------------------:|--------------------------------:|-----------------------------------:|----------------------------------:|---------------------------------:|--------------------------------:|-----------------------------------:|
| ('A1_CENTRALIZED', 'B1') |                               6 |                        20.32   |                     1.43047   |                          20.32   |                               6 |                        73.195  |                       2.35427 |                          73.195  |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A1_CENTRALIZED', 'B2') |                               6 |                       238.4    |                    12.7216    |                         238.4    |                               6 |                       290.635  |                      13.1516  |                         289.66   |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A1_CENTRALIZED', 'B3') |                               0 |                       nan      |                   nan         |                         nan      |                               0 |                       nan      |                     nan       |                         nan      |                                 6 |                                0 |                               0 |                                  0 |                                 6 |                                0 |                               0 |                                  0 |
| ('A2_EDGE', 'B1')        |                               6 |                         0.815  |                     0.120748  |                           0.815  |                               6 |                        53.66   |                       1.72416 |                          53.66   |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A2_EDGE', 'B2')        |                               6 |                         0.8375 |                     0.093314  |                           0.8375 |                               6 |                        53.0325 |                       1.75109 |                          52.9425 |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A2_EDGE', 'B3')        |                               6 |                         0.755  |                     0.0837854 |                           0.725  |                               6 |                        53.275  |                       1.86704 |                          53.38   |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |

## 2. Normality Assessment (Shapiro-Wilk Test)

| Variable | Condición | N | W Stat | p-valor | Distribución |
|:---|:---|:---|:---|:---|:---|
| `I1_T_decision_ms` | A1_CENTRALIZED + B1 | 6 | 0.8891 | 3.1348e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A1_CENTRALIZED + B2 | 6 | 0.9819 | 9.6055e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A1_CENTRALIZED + B3 | 0 | N/A | N/A | Muestra insuficiente |
| `I1_T_decision_ms` | A2_EDGE + B1 | 6 | 0.8532 | 1.6700e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A2_EDGE + B2 | 6 | 0.8687 | 2.2116e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A2_EDGE + B3 | 6 | 0.7876 | 4.5290e-02 | No normal ($p < 0.05$) |
| `I2_T_response_ms` | A1_CENTRALIZED + B1 | 6 | 0.9741 | 9.1899e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A1_CENTRALIZED + B2 | 6 | 0.9468 | 7.1398e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A1_CENTRALIZED + B3 | 0 | N/A | N/A | Muestra insuficiente |
| `I2_T_response_ms` | A2_EDGE + B1 | 6 | 0.9692 | 8.8728e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A2_EDGE + B2 | 6 | 0.9661 | 8.6540e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A2_EDGE + B3 | 6 | 0.9865 | 9.7881e-01 | Normal ($p \ge 0.05$) |

## 3. Comparative Hypothesis Testing (A1 vs A2)

| Variable | Red | N | Media A1 | Media A2 | Prueba | Estadístico | p-valor crudo | p-valor Holm | Conclusión ($lpha=0.05$) |
|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|
| `I1_T_decision_ms` | B1 | 6 | 20.32 ms | 0.81 ms | Paired t-test | 34.039 | 4.1154e-07 | 8.2307e-07 | **Significativo** |
| `I2_T_response_ms` | B1 | 6 | 73.19 ms | 53.66 ms | Paired t-test | 22.702 | 3.0831e-06 | 3.0831e-06 | **Significativo** |
| `I1_T_decision_ms` | B2 | 6 | 238.40 ms | 0.84 ms | Paired t-test | 45.714 | 9.4584e-08 | 3.5104e-07 | **Significativo** |
| `I2_T_response_ms` | B2 | 6 | 290.63 ms | 53.03 ms | Paired t-test | 46.406 | 8.7759e-08 | 3.5104e-07 | **Significativo** |

## 4. Continuity & Mitigation Analysis (McNemar Test)

Comparación pareada de variables binarias bajo red interrumpida (B3):

- **Total pares evaluados en B3:** 6
- **Pares discordantes:** A2 disponible pero A1 no ($b=6$); A1 disponible pero A2 no ($c=0$)
- **Prueba exacta de McNemar (Continuidad I3):** $p = 3.1250e-02$
  > [!TIP]
  > **Diferencia estadísticamente significativa en continuidad:** La arquitectura Edge (A2) preserva la continuidad del bucle crítico ante interrupción del canal, mientras A1 sufre pérdida total de disponibilidad.

---
*Reporte generado automáticamente por `scripts/analyze_results.py`.*