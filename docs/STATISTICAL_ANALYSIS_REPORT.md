# MEP GLP-IoT — Statistical Analysis Report
Total rows in dataset: 36
Valid trials for analysis (trial_valid=1): 36

## 1. Descriptive Summary by Condition (Architecture x Network)

|                          |   ('I1_T_decision_ms', 'count') |   ('I1_T_decision_ms', 'mean') |   ('I1_T_decision_ms', 'std') |   ('I1_T_decision_ms', 'median') |   ('I2_T_response_ms', 'count') |   ('I2_T_response_ms', 'mean') |   ('I2_T_response_ms', 'std') |   ('I2_T_response_ms', 'median') |   ('I3_event_processed', 'count') |   ('I3_event_processed', 'mean') |   ('I3_event_processed', 'std') |   ('I3_event_processed', 'median') |   ('I4_gpio_mitigation', 'count') |   ('I4_gpio_mitigation', 'mean') |   ('I4_gpio_mitigation', 'std') |   ('I4_gpio_mitigation', 'median') |
|:-------------------------|--------------------------------:|-------------------------------:|------------------------------:|---------------------------------:|--------------------------------:|-------------------------------:|------------------------------:|---------------------------------:|----------------------------------:|---------------------------------:|--------------------------------:|-----------------------------------:|----------------------------------:|---------------------------------:|--------------------------------:|-----------------------------------:|
| ('A1_CENTRALIZED', 'B1') |                               6 |                     36.2115    |                   7.8953      |                          33.175  |                               6 |                        90.361  |                       14.6499 |                          87.6065 |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A1_CENTRALIZED', 'B2') |                               6 |                    660.145     |                 133.926       |                         630.579  |                               6 |                       722.849  |                      120.955  |                         674.526  |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A1_CENTRALIZED', 'B3') |                               0 |                    nan         |                 nan           |                         nan      |                               0 |                       nan      |                      nan      |                         nan      |                                 6 |                                0 |                               0 |                                  0 |                                 6 |                                0 |                               0 |                                  0 |
| ('A2_EDGE', 'B1')        |                               6 |                      0.0455    |                   0.000547723 |                           0.0455 |                               6 |                        61.1603 |                       23.2132 |                          53.4145 |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A2_EDGE', 'B2')        |                               6 |                      0.0455    |                   0.000547723 |                           0.0455 |                               6 |                        71.2242 |                       21.7793 |                          73.34   |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |
| ('A2_EDGE', 'B3')        |                               6 |                      0.0451667 |                   0.000408248 |                           0.045  |                               6 |                        57.9813 |                       17.8094 |                          55.5915 |                                 6 |                                1 |                               0 |                                  1 |                                 6 |                                1 |                               0 |                                  1 |

## 2. Normality Assessment (Shapiro-Wilk Test)

| Variable | Condición | N | W Stat | p-valor | Distribución |
|:---|:---|:---|:---|:---|:---|
| `I1_T_decision_ms` | A1_CENTRALIZED + B1 | 6 | 0.8290 | 1.0533e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A1_CENTRALIZED + B2 | 6 | 0.9393 | 6.5383e-01 | Normal ($p \ge 0.05$) |
| `I1_T_decision_ms` | A1_CENTRALIZED + B3 | 0 | N/A | N/A | Muestra insuficiente |
| `I1_T_decision_ms` | A2_EDGE + B1 | 6 | 0.6827 | 4.0393e-03 | No normal ($p < 0.05$) |
| `I1_T_decision_ms` | A2_EDGE + B2 | 6 | 0.6827 | 4.0393e-03 | No normal ($p < 0.05$) |
| `I1_T_decision_ms` | A2_EDGE + B3 | 6 | 0.4961 | 2.0729e-05 | No normal ($p < 0.05$) |
| `I2_T_response_ms` | A1_CENTRALIZED + B1 | 6 | 0.7917 | 4.9392e-02 | No normal ($p < 0.05$) |
| `I2_T_response_ms` | A1_CENTRALIZED + B2 | 6 | 0.8726 | 2.3666e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A1_CENTRALIZED + B3 | 0 | N/A | N/A | Muestra insuficiente |
| `I2_T_response_ms` | A2_EDGE + B1 | 6 | 0.8521 | 1.6377e-01 | Normal ($p \ge 0.05$) |
| `I2_T_response_ms` | A2_EDGE + B2 | 6 | 0.7870 | 4.4786e-02 | No normal ($p < 0.05$) |
| `I2_T_response_ms` | A2_EDGE + B3 | 6 | 0.8157 | 8.0954e-02 | Normal ($p \ge 0.05$) |

## 3. Comparative Hypothesis Testing (A1 vs A2)

| Variable | Red | Pares (n) | Shapiro diff p | Media A1 | Media A2 | Prueba | Estadístico | p-valor crudo | p-valor Holm | Conclusión ($\alpha=0.05$) |
|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|
| `I1_T_decision_ms` | B1 | 6 | 0.1054 | 36.21 ms | 0.05 ms | Paired t-test | 11.220 | 9.8170e-05 | 2.0650e-04 | **Significativo** |
| `I2_T_response_ms` | B1 | 6 | 0.2446 | 90.36 ms | 61.16 ms | Paired t-test | 3.984 | 1.0491e-02 | 1.0491e-02 | **Significativo** |
| `I1_T_decision_ms` | B2 | 6 | 0.6538 | 660.15 ms | 0.05 ms | Paired t-test | 12.073 | 6.8835e-05 | 2.0650e-04 | **Significativo** |
| `I2_T_response_ms` | B2 | 6 | 0.1536 | 722.85 ms | 71.22 ms | Paired t-test | 13.972 | 3.3765e-05 | 1.3506e-04 | **Significativo** |

## 4. Continuity & Mitigation Analysis (McNemar Test)

Comparación pareada de variables binarias bajo red interrumpida (B3):

- **Total pares evaluados en B3:** 6
- **Pares discordantes:** A2 disponible pero A1 no ($b=6$); A1 disponible pero A2 no ($c=0$)
- **Prueba exacta de McNemar (Continuidad I3):** $p = 3.1250e-02$
  > [!TIP]
  > **Diferencia estadísticamente significativa en continuidad:** La arquitectura Edge (A2) preserva la continuidad del bucle crítico ante interrupción del canal, mientras A1 sufre pérdida total de disponibilidad.

---
*Reporte generado automáticamente por `scripts/analyze_results.py`.*