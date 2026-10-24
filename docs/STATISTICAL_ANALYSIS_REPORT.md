# MEP GLP-IoT — Statistical Analysis Report
Total rows in dataset: 6
Valid trials for analysis (trial_valid=1): 6

## 1. Descriptive Summary by Condition (Architecture x Network)

|                          |   ('I1_T_decision_ms', 'count') |   ('I1_T_decision_ms', 'mean') |   ('I1_T_decision_ms', 'std') |   ('I1_T_decision_ms', 'median') |   ('I2_T_response_ms', 'count') |   ('I2_T_response_ms', 'mean') |   ('I2_T_response_ms', 'std') |   ('I2_T_response_ms', 'median') |   ('I3_event_processed', 'count') |   ('I3_event_processed', 'mean') |   ('I3_event_processed', 'std') |   ('I3_event_processed', 'median') |   ('I4_gpio_mitigation', 'count') |   ('I4_gpio_mitigation', 'mean') |   ('I4_gpio_mitigation', 'std') |   ('I4_gpio_mitigation', 'median') |
|:-------------------------|--------------------------------:|-------------------------------:|------------------------------:|---------------------------------:|--------------------------------:|-------------------------------:|------------------------------:|---------------------------------:|----------------------------------:|---------------------------------:|--------------------------------:|-----------------------------------:|----------------------------------:|---------------------------------:|--------------------------------:|-----------------------------------:|
| ('A1_CENTRALIZED', 'B1') |                               1 |                          18.4  |                           nan |                            18.4  |                               1 |                          71.6  |                           nan |                            71.6  |                                 1 |                                1 |                             nan |                                  1 |                                 1 |                                1 |                             nan |                                  1 |
| ('A1_CENTRALIZED', 'B2') |                               1 |                         224.5  |                           nan |                           224.5  |                               1 |                         277.7  |                           nan |                           277.7  |                                 1 |                                1 |                             nan |                                  1 |                                 1 |                                1 |                             nan |                                  1 |
| ('A1_CENTRALIZED', 'B3') |                               0 |                         nan    |                           nan |                           nan    |                               0 |                         nan    |                           nan |                           nan    |                                 1 |                                0 |                             nan |                                  0 |                                 1 |                                0 |                             nan |                                  0 |
| ('A2_EDGE', 'B1')        |                               1 |                           0.85 |                           nan |                             0.85 |                               1 |                          54.05 |                           nan |                            54.05 |                                 1 |                                1 |                             nan |                                  1 |                                 1 |                                1 |                             nan |                                  1 |
| ('A2_EDGE', 'B2')        |                               1 |                           0.85 |                           nan |                             0.85 |                               1 |                          54.05 |                           nan |                            54.05 |                                 1 |                                1 |                             nan |                                  1 |                                 1 |                                1 |                             nan |                                  1 |
| ('A2_EDGE', 'B3')        |                               1 |                           0.85 |                           nan |                             0.85 |                               1 |                          54.05 |                           nan |                            54.05 |                                 1 |                                1 |                             nan |                                  1 |                                 1 |                                1 |                             nan |                                  1 |

## 2. Normality Assessment (Shapiro-Wilk Test)

| Variable | Condición | N | W Stat | p-valor | Distribución |
|:---|:---|:---|:---|:---|:---|
| `I1_T_decision_ms` | A1_CENTRALIZED + B1 | 1 | N/A | N/A | Muestra insuficiente |
| `I1_T_decision_ms` | A1_CENTRALIZED + B2 | 1 | N/A | N/A | Muestra insuficiente |
| `I1_T_decision_ms` | A1_CENTRALIZED + B3 | 0 | N/A | N/A | Muestra insuficiente |
| `I1_T_decision_ms` | A2_EDGE + B1 | 1 | N/A | N/A | Muestra insuficiente |
| `I1_T_decision_ms` | A2_EDGE + B2 | 1 | N/A | N/A | Muestra insuficiente |
| `I1_T_decision_ms` | A2_EDGE + B3 | 1 | N/A | N/A | Muestra insuficiente |
| `I2_T_response_ms` | A1_CENTRALIZED + B1 | 1 | N/A | N/A | Muestra insuficiente |
| `I2_T_response_ms` | A1_CENTRALIZED + B2 | 1 | N/A | N/A | Muestra insuficiente |
| `I2_T_response_ms` | A1_CENTRALIZED + B3 | 0 | N/A | N/A | Muestra insuficiente |
| `I2_T_response_ms` | A2_EDGE + B1 | 1 | N/A | N/A | Muestra insuficiente |
| `I2_T_response_ms` | A2_EDGE + B2 | 1 | N/A | N/A | Muestra insuficiente |
| `I2_T_response_ms` | A2_EDGE + B3 | 1 | N/A | N/A | Muestra insuficiente |

## 3. Comparative Hypothesis Testing (A1 vs A2)

| Variable | Red | N | Media A1 | Media A2 | Prueba | Estadístico | p-valor crudo | p-valor Holm | Conclusión ($lpha=0.05$) |
|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|

## 4. Continuity & Mitigation Analysis (McNemar Test)

Comparación pareada de variables binarias bajo red interrumpida (B3):

- **Total pares evaluados en B3:** 1
- **Pares discordantes:** A2 disponible pero A1 no ($b=1$); A1 disponible pero A2 no ($c=0$)
- **Prueba exacta de McNemar (Continuidad I3):** $p = 1.0000e+00$

---
*Reporte generado automáticamente por `scripts/analyze_results.py`.*