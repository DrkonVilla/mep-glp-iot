# MEP GLP-IoT — Sistema de Identificación y Nomenclatura de Trials
**Documento Normativo — Entregable 4**
**Proyecto:** Arquitectura IoT edge-autónoma basada en MQTT y virtualización con Docker para detección y mitigación de fugas de GLP  

---

## 1. Justificación Metodológica

En estudios experimentales de sistemas embebidos e IoT, la trazabilidad estricta de cada corrida es indispensable para auditoría científica y reproducibilidad. Se prohíbe el uso de identificadores arbitrarios o informales (e.g., `prueba1.csv`, `test_final.csv`), ya que imposibilitan el emparejamiento estadístico (*paired testing*) y enmascaran el orden de presentación.

Cada corrida experimental debe poseer un identificador unívoco congelado antes de disparar el estímulo físico o simulado.

---

## 2. Anatomía de la Nomenclatura de Trials

El identificador de cada ensayo sigue la expresión regular:
```regex
^(P\d{2}|EXP|SAT_S\d)_(A1|A2)_(B1|B2|B3)_R(\d{2})$
```

### Componentes:

| Campo | Significado | Opciones Válidas | Descripción |
|:---|:---|:---|:---|
| **Fase** | Etapa del estudio | `P01` | Prepiloto de calibración y caracterización inicial. |
| | | `EXP` | Experimento factorial formal definitivo ($2 \times 3$). |
| | | `SAT_S0`..`SAT_S7` | Ensayos satélite de robustez (basal, fallas, recuperación). |
| **Arquitectura** | Modo evaluado | `A1` | Arquitectura centralizada (bucle de control en host/broker). |
| | | `A2` | Arquitectura edge-autónoma (bucle local en microcontrolador). |
| **Red** | Condición de canal | `B1` | Canal ideal sin degradación artificial (proxy normal). |
| | | `B2` | Canal degradado (latencia/jitter/pérdida con `tc netem`). |
| | | `B3` | Canal interrumpido (`docker pause mep_net_proxy`). |
| **Repetición** | Réplica numerada | `R01`..`R99` | Número de repetición dentro de la celda experimental. |

---

## 3. Ejemplos Estándar

### 3.1 Prepiloto (`P01`)
- `P01_A1_B1_R01`: Prepiloto, arquitectura A1 Centralizada, red normal B1, repetición 1.
- `P01_A2_B1_R01`: Prepiloto, arquitectura A2 Edge, red normal B1, repetición 1 (par de `P01_A1_B1_R01`).
- `P01_A1_B2_R01`: Prepiloto, arquitectura A1 Centralizada, red degradada B2, repetición 1.
- `P01_A2_B2_R01`: Prepiloto, arquitectura A2 Edge, red degradada B2, repetición 1.
- `P01_A1_B3_R01`: Prepiloto, arquitectura A1 Centralizada, red interrumpida B3, repetición 1.
- `P01_A2_B3_R01`: Prepiloto, arquitectura A2 Edge, red interrumpida B3, repetición 1.

### 3.2 Experimento Formal Definitivo (`EXP`)
- `EXP_A1_B1_R01` hasta `EXP_A1_B1_R30`
- `EXP_A2_B1_R01` hasta `EXP_A2_B1_R30`
- `EXP_A1_B2_R01` hasta `EXP_A1_B2_R30`
- `EXP_A2_B2_R01` hasta `EXP_A2_B2_R30`
- `EXP_A1_B3_R01` hasta `EXP_A1_B3_R30`
- `EXP_A2_B3_R01` hasta `EXP_A2_B3_R30`

### 3.3 Ensayos Satélite (`SAT`)
- `SAT_S0_A2_B1_R01`: Prueba de falsas alarmas en condición basal prolongada.
- `SAT_S5_A2_B3_R01`: Prueba de tiempo de recuperación ($I_8$) tras restaurar la red.
- `SAT_S6_A2_B1_R01`: Prueba de inyección de falla de sensor (desconexión o saturación).
- `SAT_S7_A2_B1_R01`: Prueba de rechazo de comando inseguro (`OFF` durante alerta activa).

---

## 4. Estructura de Bloques Pareados (Counterbalancing)

Para evitar sesgos por fatiga térmica del sensor, acumulación de gas residual o calentamiento del microcontrolador, los ensayos en cada nivel de red se agrupan en **bloques pareados** con orden alternado:

```
Bloque 1 (B1):  [Ensayo 1: A1]  →  [Washout]  →  [Ensayo 2: A2]    (Orden: A1_then_A2)
Bloque 2 (B1):  [Ensayo 3: A2]  →  [Washout]  →  [Ensayo 4: A1]    (Orden: A2_then_A1)
Bloque 3 (B2):  [Ensayo 5: A1]  →  [Washout]  →  [Ensayo 6: A2]    (Orden: A1_then_A2)
Bloque 4 (B2):  [Ensayo 7: A2]  →  [Washout]  →  [Ensayo 8: A1]    (Orden: A2_then_A1)
```

Las listas completas de ejecución se encuentran generadas en:
- `config/trial_schedule_prepilot.csv`
- `config/trial_schedule_experiment.csv`
