# MEP GLP IoT — Pre-Pilot Readiness Audit

| Criterio | Estado | Evidencia |
|---|---|---|
| Criterio 1: Paridad de reglas A1/A2 | **PASS** | 6 vectores frontera producen la misma clasificación en A1 y A2 |
| Criterio 2: EMQX telemetry/status/command/ack | **BLOCKED_BY_HARDWARE** | Requiere Docker Desktop + EMQX + ESP32 conectados y evidencia runtime de los cuatro flujos |
| Criterio 3: Fila CSV automática | **PASS** | Round-trip real de 1 fila y 53 columnas verificado |
| Criterio 4: B1/B3 reproducibles | **BLOCKED_BY_HARDWARE** | Requiere conmutación real del proxy/broker con ESP32 conectado |
| Criterio 5: B2 observado en tráfico real | **BLOCKED_BY_HARDWARE** | Falta preflight RTT/entrega medido por el ESP32 a través del proxy |
| Criterio 6: Dominio único de reloj I1/I2 | **PASS** | Contrato estático: estímulo, umbral, decisión y actuación usan el reloj monotónico del ESP32; captura física aún pendiente |
| Criterio 7: I4 lógico vs físico | **PASS** | I4 GPIO puede registrarse y I4 físico permanece explícitamente NA sin ventilador/feedback |
| Criterio 8: Sin concentraciones absolutas no calibradas | **PASS** | Esquema congelado de 53 campos libre de unidades de concentración absoluta |

## Interpretación

- **PASS**: existe evidencia verificable para el alcance indicado.
- **BLOCKED_BY_HARDWARE**: el contrato/software existe, pero falta evidencia del runtime físico/local exigido por el criterio.
- **FAIL**: la implementación contradice el criterio y debe corregirse antes del piloto.

> Un bloqueo no se transforma en PASS por inferencia. Los criterios de red/broker requieren evidencia capturada en el host Windows con Docker Desktop y el ESP32 real.
