# MEP GLP IoT — Diseño de Implementación Pre-Piloto v1.0

## 1. Objetivo
Construir un Producto Experimental Mínimo (MEP) capaz de ejecutar el protocolo pre-piloto para comparar dos arquitecturas IoT sobre el mismo prototipo físico:

- **A1 — Centralizada mediada por broker:** el ESP32 publica telemetría; un servicio central decide; la orden vuelve por MQTT.
- **A2 — Edge-autónoma:** el ESP32 detecta, clasifica y ejecuta la acción localmente; MQTT queda para supervisión/configuración.

El MEP debe producir trazas reproducibles para los indicadores I1–I8 sin afirmar concentraciones en ppm ni mitigación física por ventilación hasta que el actuador real sea integrado.

## 2. Entorno de ejecución
- **Host:** Windows 11.
- **Contenedores:** Docker Desktop con backend WSL2.
- **Firmware:** ESP32-WROOM-32, desarrollado inicialmente con Arduino IDE o PlatformIO.
- **Broker:** EMQX Community en Docker.
- **Orquestador/logger:** Python en Windows o contenedor dedicado; para acceso USB/serial se recomienda ejecutarlo en Windows durante la fase inicial.

## 3. Hardware disponible y mapa de pines
Se preserva el cableado ya existente del prototipo.

| Señal | GPIO | Estado |
|---|---:|---|
| MQ-2 ADC | 34 | Disponible / existente |
| MQ-5 ADC | 35 | Disponible / existente |
| LED verde | 25 | Disponible / existente |
| LED rojo | 23 | Disponible / existente |
| Buzzer activo | 19 | Disponible / existente |
| STIMULUS_SYNC | 27 | Reservado para microinterruptor/pulsador sincronizado |
| MITIGATION_FAN | 26 | Reservado para futuro relé/MOSFET del ventilador |
| ACTUATOR_FB | 32 | Reservado para feedback físico futuro |

### Regla transitoria de actuación
Mientras no exista ventilador:
- NORMAL → LED verde encendido, LED rojo y buzzer apagados.
- WARNING → LED rojo con patrón visual, buzzer según política definida.
- ALERT → LED rojo + buzzer + `GPIO_MITIGATION` lógico activo.
- `I4_gpio_mitigation` puede medirse.
- `I4_physical_mitigation = NA` hasta integrar ventilador real.

## 4. Arquitectura lógica

### A1 — Centralizada
`MQ-2/MQ-5 → ESP32 → MQTT → EMQX → decision-service → EMQX → ESP32 → LED/Buzzer/GPIO_MITIGATION`

El ESP32 no ejecuta la regla de decisión crítica en A1. Solo adquiere, publica y ejecuta órdenes válidas recibidas desde el servicio central.

### A2 — Edge-autónoma
`MQ-2/MQ-5 → ESP32 → motor de reglas local → LED/Buzzer/GPIO_MITIGATION`

En paralelo:
`ESP32 → MQTT → EMQX → supervisión/logger`

La comunicación MQTT nunca bloquea el lazo crítico local.

## 5. Infraestructura Docker
El `docker-compose.yml` contendrá como mínimo:

1. `emqx` — broker MQTT.
2. `decision-service` — servicio central A1.
3. `network-impairment-proxy` — punto único de entrada MQTT desde el ESP32 para aplicar degradación de red en B2.

### Decisión de red para Windows + Docker Desktop
No se aplicará `tc netem` directamente sobre `docker0` del host/WSL suponiendo que representa el camino del ESP32 físico.

El ESP32 se conectará siempre al puerto publicado del `network-impairment-proxy`. Ese contenedor reenviará tráfico hacia EMQX y dispondrá de `NET_ADMIN` para aplicar `tc/netem` sobre su propia interfaz.

Esto permite:
- B1: proxy sin qdisc de degradación.
- B2: qdisc `netem` dentro del proxy.
- B3: broker detenido/pausado o proxy bloqueado según escenario.

Los valores exactos de latencia/jitter/pérdida no se congelan antes del piloto. Deben verificarse empíricamente mediante trazas/RTT y registrarse en el CSV.

## 6. Topics MQTT
Convención preliminar:

- `glp/<device_id>/telemetry`
- `glp/<device_id>/status`
- `glp/<device_id>/alert`
- `glp/<device_id>/command`
- `glp/<device_id>/ack`
- `glp/<device_id>/config`

### QoS preliminar
- Telemetry: QoS 0.
- Alert/Command/Ack: QoS 1.
- Status: retained + LWT.

Los QoS se mantienen iguales entre A1 y A2 para no introducir un confusor arquitectónico.

## 7. Motor de reglas
Umbrales provisionales pre-piloto, sujetos a revisión tras caracterización basal:

- NORMAL: `max(delta_mq2, delta_mq5) < 150`
- WARNING: `150 <= max(delta) < 400`
- ALERT: `max(delta) >= 400`

No se expresarán como ppm.

## 8. Sincronización temporal
### I1 / I2
Todos los tiempos físicos del trial se estampan con `esp_timer_get_time()` en el ESP32:
- `t_stimulus_us`
- `t_threshold_us`
- `t_decision_us`
- `t_actuation_gpio_us`
- `t_actuator_feedback_us` (cuando exista)

### I8
Se mide exclusivamente en el orquestador con `time.monotonic_ns()`:
- `t0_broker_ready_ns`
- `t1_first_valid_telemetry_ns`

Nunca se restan timestamps de relojes distintos.

## 9. Ground truth físico
El inicio de cada estímulo físico debe producir simultáneamente un flanco en `GPIO_STIMULUS_SYNC` (GPIO 27). No se acepta como medición definitiva el método “operador libera estímulo y luego pulsa botón” porque introduce tiempo de reacción humano.

Hasta disponer del mecanismo solidario, las pruebas pueden desarrollar firmware/logging, pero no se considerarán ensayos físicos definitivos de I2.

## 10. Logger maestro
Una fila representa un trial completo, no una muestra ADC. El logger conserva los 53 campos pre-piloto y añade trazabilidad de sesión y exclusión.

Campos mínimos críticos:
- identidad: `session_id`, `trial_id`, `block_id`, `pair_order`, `scenario_id`
- factores: `architecture_mode`, `network_condition`
- ground truth: `ground_truth_event`, `stimulus_id`, `stimulus_method`
- sensores/baseline: valores raw, baseline, SD, deltas
- tiempos monotónicos
- I1–I8
- parámetros de red realmente aplicados
- `trial_valid`, `exclusion_reason`, `notes`

## 11. Códigos de exclusión congelados
- `ERR_01_BASELINE_UNSTABLE`
- `ERR_02_RIG_MECHANICAL_FAULT`
- `ERR_03_STIMULUS_DISPATCH_FAIL`
- `ERR_04_LOGGER_CORRUPTION`
- `ERR_05_NETEM_MISMATCH`
- `ERR_06_ESP32_UNEXPECTED_RESET`

Un resultado inesperado no es criterio de exclusión.

## 12. Estados del firmware
Estados operativos mínimos:
- `BOOT`
- `WARMUP`
- `BASELINE_ACQUIRE`
- `READY`
- `TRIAL_ACTIVE`
- `ALERT_ACTIVE`
- `WASHOUT`
- `FAULT`

La arquitectura (`A1`/`A2`) es un modo, no un estado.

## 13. Seguridad de comandos
En A2, si `risk_state == ALERT`, un comando remoto `FAN_OFF`/`MITIGATION_OFF` debe ser rechazado localmente y devolver ACK con:
- `status = REJECTED`
- `reason = ACTIVE_ALERT`

En A1, para evitar construir una línea base artificialmente insegura, el comportamiento de seguridad debe definirse explícitamente. Para la comparación principal de resiliencia, la diferencia entre A1 y A2 será la ubicación de la decisión crítica, no la ausencia deliberada de salvaguardas elementales.

## 14. Principio de comparación justa
A1 y A2 usarán:
- mismo ESP32
- mismos sensores
- mismos umbrales/reglas
- mismos QoS/topics relevantes
- mismo actuador lógico
- mismo patrón de estímulo
- mismos escenarios de red

Solo cambia dónde se toma la decisión crítica.

## 15. Pruebas del MEP antes del piloto
### Firmware
- lectura MQ-2/MQ-5
- baseline y delta
- cambio A1/A2
- timestamps monotónicos
- activación LED/buzzer/GPIO
- rechazo de comando inseguro en A2
- detección de reset/fallo

### MQTT
- publish/subscribe
- LWT/status retained
- command/ack
- reconexión

### A1 backend
- recibe telemetría
- ejecuta las mismas reglas que A2
- publica `ACTIVATE_ALERT`

### Network impairment
- confirmar con medición que B2 modifica tráfico real ESP32↔EMQX
- registrar valores observados, no solo configurados

### Logger
- una fila por trial
- campos obligatorios presentes
- NA explícito cuando no aplica
- exclusiones auditables

## 16. Fases de implementación
### Fase 1 — MEP sin ventilador
Implementar A1/A2, EMQX, backend, logger, GPIO_STIMULUS_SYNC lógico, LED/buzzer, B1/B3 y estructura de B2.

### Fase 2 — Network impairment verificado
Validar B2 sobre tráfico físico del ESP32 y realizar pruebas de degradación.

### Fase 3 — Actuador físico
Integrar ventilador DC + relé/MOSFET y, si es posible, feedback físico.

### Fase 4 — Piloto
Ejecutar 8–10 pares contrabalanceados y fijar `k`, ventana basal, B2 oficial, `Tmax`, SESOI y N definitivo.

## 17. Criterio de salida del MEP
El MEP está listo para piloto cuando:
1. A1 y A2 ejecutan las mismas reglas con distinta ubicación de decisión.
2. EMQX registra telemetría/status/command/ack.
3. El logger crea un trial completo sin intervención manual sobre el CSV.
4. B1 y B3 son reproducibles.
5. B2 ha sido verificado sobre tráfico real del ESP32.
6. I1/I2 se calculan con reloj único ESP32 cuando existe `STIMULUS_SYNC` válido.
7. I4 distingue GPIO lógico de mitigación física.
8. Ningún valor ppm es reportado.
