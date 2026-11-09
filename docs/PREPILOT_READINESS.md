# MEP GLP IoT — Pre-Pilot Readiness Audit

| Criterio | Estado | Evidencia |
|---|---|---|
| Criterio 1: Paridad de reglas A1/A2 | **PASS** | 6 vectores frontera producen la misma clasificación en A1 y A2 |
| Criterio 2: EMQX telemetry/status/command/ack | **PASS** | Evidencia runtime confirma los cuatro flujos MQTT |
| Criterio 3: Fila CSV automática | **PASS** | Round-trip real de 1 fila y 53 columnas verificado |
| Criterio 4: B1/B3 reproducibles | **PASS** | Evidencia runtime confirma B1 normal y B3 interrupción con ESP32 |
| Criterio 5: B2 observado en tráfico real | **PASS** | RTT observado=238.4 ms; entrega=90.0% |
| Criterio 6: Dominio único de reloj I1/I2 | **PASS** | Contrato firmware y captura runtime STIMULUS_SYNC verificados |
| Criterio 7: I4 lógico vs físico | **PASS** | I4 GPIO puede registrarse y I4 físico permanece explícitamente NA sin ventilador/feedback |
| Criterio 8: Sin concentraciones absolutas no calibradas | **PASS** | Esquema congelado de 53 campos libre de unidades de concentración absoluta |

## Interpretación

- **PASS**: existe evidencia verificable para el alcance indicado.
- **BLOCKED_BY_HARDWARE**: el contrato/software existe, pero falta evidencia del runtime físico/local exigido por el criterio.
- **FAIL**: la implementación contradice el criterio y debe corregirse antes del piloto.

> Un bloqueo no se transforma en PASS por inferencia. Los criterios de red/broker requieren evidencia capturada en el host Windows con Docker Desktop y el ESP32 real.
