# Declaración Formal de Validación del Actuador (Entregable 08)

## 1. Alcance de la Validación Realizada en el Prototipo Físico (`esp32-01`)
Durante la ejecución real del prepiloto físico (`N = 6` ejecuciones en `3` pares) y del experimento definitivo (`N = 36` ejecuciones individuales organizadas en `18` pares contrabalanceados) sobre el nodo físico **ESP32-WROOM-32 (`COM5`)**, se verificó instrumentalmente la activación lógica del pin de mitigación **`GPIO26` (`PIN_ACTUATOR_OUT = 26`)**:

- **Registro temporal en dominio único de reloj (`esp_timer_get_time()`):** El firmware registra en microsegundos el instante exacto de cruce de umbral (`t_threshold_us`), el instante de decisión (`t_decision_us`) y el instante de conmutación eléctrica `HIGH (3.3 V)` en `GPIO26` (`t_actuation_gpio_us`).
- **Indicador de mitigación lógica (`I4_gpio_mitigation`):**
  - En la arquitectura **Edge-Autónoma (`A2_EDGE`)**, `GPIO26` conmutó a `HIGH` en el **100% de los ensayos** (`B1`, `B2` y `B3`), con un tiempo real medido de conmutación `T_actuation_ms` entre `0.145 ms` y `0.208 ms` tras la decisión local.
  - En la arquitectura **Centralizada (`A1_CENTRALIZED`)**, `GPIO26` conmutó a `HIGH` en `B1` y `B2` tras recibir el comando MQTT `SET_RISK_STATE=ALERT` directamente desde EMQX a través de `mep_net_proxy`, pero permaneció en `LOW` (`I4_gpio_mitigation = 0`) en el **100% de los ensayos bajo interrupción de red (`B3`)**.

## 2. Declaración Metodológica sobre Mitigación Física Independiente (`I4_physical_mitigation`)
De conformidad con las reglas de integridad científica del protocolo congelado (`docs/frozen/PROTOCOL_FREEZE.md` y `host/trial_schema.py`):
- El pin `GPIO32` (`PIN_ACTUATOR_FEEDBACK = 32`) está reservado para un sensor físico independiente de retroalimentación mecánica/eléctrica (sensor de corriente INA219, tacómetro Hall o interruptor de flujo de aire de un extractor mecánico).
- En la configuración física actual del banco de pruebas, no se encuentra acoplado dicho transductor secundario independiente en `GPIO32`.
- Por consiguiente, **todos los registros mantienen explícitamente `I4_physical_mitigation = "NA"`** y `t_actuator_feedback_us = None`, separando de forma rigurosa y auditable la **mitigación lógica verificada en `GPIO26` (`I4_gpio_mitigation`)** de la **mitigación física mecánica (`I4_physical_mitigation`)**.
