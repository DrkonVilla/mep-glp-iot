# Gemelo Digital EXPOSIS 2026 — Diseño Técnico v1.0

## 1. Propósito

Construir una capa demostrativa de visualización ciberfísica para EXPOSIS 2026 que represente un **pequeño restaurante con tres puntos de cocción, un nodo sensor central ESP32 + MQ-2/MQ-5 y un sistema de ventilación**, sincronizable con el MEP GLP IoT existente o capaz de operar en modo de simulación.

El gemelo digital debe permitir explicar visualmente:

- la evolución `NORMAL → WARNING → ALERT`;
- la diferencia entre **A1 — arquitectura centralizada mediada por broker** y **A2 — arquitectura edge-autónoma**;
- las condiciones de red **B1 normal**, **B2 degradada** y **B3 interrumpida/offline**;
- la diferencia entre actuación lógica y confirmación física;
- la continuidad conceptual del lazo crítico Edge cuando la ruta MQTT deja de estar disponible.

El producto es un **prototipo demostrativo pre-piloto**. No modifica la hipótesis, variables, indicadores, reglas ni protocolo experimental del MEP científico.

## 2. Principio de separación

El gemelo es una capa de observación y divulgación; no forma parte del lazo crítico de control.

```text
MEP científico
ESP32 → Proxy → EMQX → Decision Service A1
                 │
                 └── lectura/observación → Twin Gateway → WebSocket → Digital Twin UI
```

Si el navegador, Twin Gateway o frontend fallan, el MEP debe continuar operando sin depender de ellos.

### 2.1 Regla de no interferencia

En modo `LIVE`, el Twin Gateway **no publica comandos de control** al ESP32. Se limita a observar telemetría, estado, comandos A1 y ACKs.

En modo `SIMULATION`, el simulador puede publicar telemetría sintética usando exclusivamente un `device_id` reservado para demostración (`demo-twin-01`), sin reutilizar `esp32-01`.

## 3. Alcance congelado del MVP

Una aplicación web 3D de una sola pantalla que:

1. representa un restaurante con tres puntos de cocción;
2. representa un nodo sensor central MQ-2/MQ-5 sobre ESP32;
3. representa un extractor/ventilación;
4. visualiza `NORMAL`, `WARNING` y `ALERT`;
5. permite demostrar A1 y A2;
6. permite demostrar B1, B2 y B3;
7. dispone de modo `LIVE` y `SIMULATION` claramente diferenciados;
8. incluye demo automática de aproximadamente 30–32 s;
9. consume el MEP mediante MQTT + WebSocket sin modificar el firmware para este MVP;
10. distingue mitigación lógica de confirmación física.

## 4. Fuera de alcance

No forman parte de esta versión:

- machine learning, XGBoost, HMM o filtros de partículas;
- Gemini, Langflow o asistentes IA;
- PostgreSQL u otra base de datos persistente;
- usuarios, autenticación, JWT o roles;
- reportes PDF/DOCX;
- despliegue cloud;
- aplicación móvil;
- CFD o simulación física de dispersión de GLP;
- estimación de ppm, %LEL o concentración absoluta;
- múltiples nodos físicos reales;
- modificación de hipótesis, VI, VD, I1–I8 o protocolo experimental;
- uso del gemelo como evidencia inferencial del paper.

## 5. Baseline técnico del MEP que se preserva

El gemelo se diseña alrededor de los contratos actuales del MEP:

- Broker: EMQX.
- Entrada experimental del ESP32: proxy MQTT publicado en host `:1883`.
- Acceso directo host/instrumentación a EMQX: `127.0.0.1:1884`.
- Dashboard EMQX: `:18083`.
- Decision Service A1 ya suscrito a `glp/+/telemetry`.
- Regla de riesgo compartida:
  - `NORMAL`: `max(delta_mq2, delta_mq5) < 150`.
  - `WARNING`: `150 <= max(delta_mq2, delta_mq5) < 400`.
  - `ALERT`: `max(delta_mq2, delta_mq5) >= 400`.
- Umbrales explícitamente provisionales de pre-piloto.

### 5.1 Topics existentes

```text
glp/<device_id>/telemetry
glp/<device_id>/status
glp/<device_id>/alert
glp/<device_id>/command
glp/<device_id>/ack
glp/<device_id>/config
```

El gemelo observará principalmente:

```text
glp/+/telemetry
glp/+/status
glp/+/command
glp/+/ack
```

No necesita consumir `/config` para la visualización.

## 6. Arquitectura propuesta

```text
                        ┌──────────────────────────────┐
                        │     DIGITAL TWIN FRONTEND    │
                        │ React + Vite + R3F/Three.js  │
                        └──────────────▲───────────────┘
                                       │ WebSocket :8765
                                       │
                        ┌──────────────┴───────────────┐
                        │       Twin Gateway Python    │
                        │ MQTT Adapter + Twin State    │
                        │ Simulator + WS broadcaster   │
                        └──────────▲─────────▲─────────┘
                                   │         │
                                :1884      simulator
                                   │         │
                                   ▼         │
                                 EMQX ◄──────┘
                                 ▲   ▲
                                 │   └──── Decision Service A1
                                 │
                              Proxy :1883
                                 ▲
                                 │
                             ESP32 físico
```

### 6.1 Decisión de red

- El ESP32 experimental continúa usando la ruta `host:1883 → network-impairment-proxy → EMQX`.
- El Twin Gateway usa `127.0.0.1:1884 → EMQX`.

Motivo: la interfaz de observación no debe atravesar `netem` y confundirse con el factor experimental que se aplica al nodo.

## 7. Stack del gemelo

### 7.1 Gateway

- Python 3.10+ compatible con el entorno existente.
- `paho-mqtt==2.1.0`.
- `asyncio`.
- librería WebSocket ligera (`websockets` o equivalente mínimo).

No se requiere FastAPI para el MVP.

### 7.2 Frontend

- Vite.
- React.
- TypeScript.
- Three.js mediante React Three Fiber.
- Drei para utilidades de cámara/escena.
- Zustand opcional para estado global si simplifica el flujo.

No se utilizará Next.js: la demo local no necesita SSR, routing complejo ni despliegue cloud.

## 8. Estructura prevista

```text
exposis_twin/
├── README.md
├── gateway/
│   ├── requirements.txt
│   ├── twin_gateway.py
│   ├── mqtt_adapter.py
│   ├── simulator.py
│   └── twin_state.py
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx
│       ├── scene/
│       │   ├── RestaurantScene.tsx
│       │   ├── CookingStation.tsx
│       │   ├── SensorNode.tsx
│       │   ├── VentilationFan.tsx
│       │   ├── RiskZone.tsx
│       │   └── AirflowParticles.tsx
│       ├── dashboard/
│       │   ├── SystemStatus.tsx
│       │   ├── SensorCard.tsx
│       │   ├── ArchitectureFlow.tsx
│       │   ├── DemoControls.tsx
│       │   └── NetworkStatus.tsx
│       ├── store/
│       │   └── twinStore.ts
│       └── services/
│           └── websocket.ts
└── tests/
```

La nueva carpeta queda aislada de `firmware/`, `host/`, `docker/` e `integration/`.

## 9. Contrato MQTT observado

### 9.1 Telemetría real

El firmware actual publica un payload equivalente a:

```json
{
  "seq": 152,
  "device_id": "esp32-01",
  "trial_id": "T001",
  "arch_mode": "A2_EDGE",
  "raw_mq2": 812,
  "raw_mq5": 907,
  "baseline_mq2": 800.0,
  "baseline_mq5": 900.0,
  "delta_mq2": 12.0,
  "delta_mq5": 7.0
}
```

El gateway no sustituye esta estructura; la transforma a un snapshot de UI.

### 9.2 A1

Para A1, el Decision Service existente evalúa únicamente mensajes con `arch_mode = A1_CENTRALIZED` y puede publicar un comando:

```json
{
  "cmd": "SET_RISK_STATE",
  "target_state": "ALERT",
  "seq": 152,
  "device_id": "esp32-01",
  "trial_id": "T001"
}
```

El gemelo observa ese flujo y lo representa visualmente. No debe duplicar una segunda ruta de decisión A1 para el nodo real.

### 9.3 A2

Para `A2_EDGE`, la UI representa el estado derivado de la misma regla determinista sobre `delta_mq2` y `delta_mq5`. Esta derivación es solo de visualización; no toma control del ESP32.

## 10. Contrato normalizado Twin Gateway → Frontend

El gateway emitirá snapshots WebSocket similares a:

```json
{
  "type": "snapshot",
  "source": "SIMULATION",
  "deviceId": "demo-twin-01",
  "architecture": "A2_EDGE",
  "networkCondition": "B1",
  "brokerConnected": true,
  "deviceOnline": true,
  "telemetryFresh": true,
  "sensors": {
    "mq2": {"raw": 812, "baseline": 800, "delta": 12},
    "mq5": {"raw": 907, "baseline": 900, "delta": 7}
  },
  "risk": "NORMAL",
  "actuation": {
    "logicalMitigation": false,
    "physicalMitigation": null
  },
  "network": {
    "latencyTargetMs": null,
    "jitterTargetMs": null,
    "lossTargetPct": null
  },
  "observability": {
    "lastTelemetryAgeMs": 120,
    "localStateObservable": true
  }
}
```

### 10.1 Significado de campos críticos

- `brokerConnected`: conexión Twin Gateway ↔ EMQX.
- `deviceOnline`: estado observado del dispositivo, independiente del gateway.
- `telemetryFresh`: frescura de telemetría según criterio UI.
- `localStateObservable`: indica si el gemelo puede afirmar que conoce el estado interno actual del nodo.
- `logicalMitigation`: actuación lógica derivada/observada.
- `physicalMitigation`: confirmación física independiente; permanece `null` mientras no exista feedback real.

## 11. Fuente de datos

### 11.1 LIVE

- `device_id = esp32-01`.
- Consume telemetría real desde EMQX.
- Los controles que alteran sintéticamente MQ-2/MQ-5 o riesgo se deshabilitan.
- Debe mostrarse permanentemente `LIVE — ESP32-01`.
- Si el dispositivo deja de enviar telemetría, la UI pasa a estado obsoleto/offline; no inventa continuidad interna.

### 11.2 SIMULATION

- `device_id = demo-twin-01`.
- Debe mostrarse permanentemente `MODO DEMOSTRACIÓN — DATOS SINTÉTICOS`.
- Permite ejecutar NORMAL/WARNING/ALERT, A1/A2 y B1/B2/B3.
- En A1, la telemetría sintética puede publicarse a EMQX para que el Decision Service real produzca el comando.
- En A2, el simulador mantiene un estado local sintético y publica telemetría para supervisión.

## 12. Estados visuales de riesgo

### 12.1 NORMAL

- halo verde en sensor;
- LED virtual verde;
- extractor detenido;
- sin zona de riesgo roja;
- texto `NORMAL`.

### 12.2 WARNING / PRECAUCIÓN

- halo ámbar pulsante;
- zona ámbar translúcida;
- partículas ilustrativas leves;
- texto `PRECAUCIÓN`;
- no activar mitigación crítica automáticamente salvo que el estado lógico existente así lo indique.

### 12.3 ALERT

- halo y zona roja pulsante;
- LED rojo virtual;
- buzzer representado visualmente;
- si `logicalMitigation=true`, extractor virtual gira;
- `physicalMitigation=null` se muestra como `CONFIRMACIÓN FÍSICA: N/D`.

## 13. Escenario 3D

### 13.1 Restaurante

Escala visual aproximada 8 m × 6 m, solo con fines gráficos.

Elementos mínimos:

- piso y paredes;
- mesón posterior;
- tres estaciones de cocción etiquetadas `COCINA 01`, `COCINA 02`, `COCINA 03`;
- nodo central etiquetado `ESP32-01 / MQ-2 / MQ-5`;
- extractor/ventilador;
- zona cliente simplificada;
- iluminación sobria.

### 13.2 Fuente visual del evento

En simulación puede seleccionarse `COCINA 2` como fuente de evento para la demo automática. Esto solo indica origen visual del escenario; no implica disponer de un sensor por cocina.

### 13.3 Partículas

Las partículas de “gas” y “flujo” son ilustrativas. No representan CFD, concentración, radio peligroso ni dispersión científicamente calculada.

## 14. Cámaras

Solo tres cámaras:

1. `GENERAL`: vista isométrica del restaurante completo.
2. `COCINAS`: acercamiento a los tres puntos de cocción.
3. `SENSOR`: acercamiento a ESP32 + MQ-2/MQ-5.

No se requiere primera persona.

## 15. Layout de pantalla

Pantalla única 16:9:

- escena 3D: ~68 %;
- panel derecho: ~32 %;
- header: ~8 % de altura;
- controles inferiores: ~14 %.

Panel derecho:

- estado de riesgo;
- arquitectura;
- condición de red;
- fuente de datos;
- MQ-2 y MQ-5 (`raw`, baseline, delta);
- broker/device online;
- mitigación lógica y física;
- edad de última telemetría.

Franja inferior:

- flujo A1/A2 animado;
- controles de arquitectura, red, escenario, cámara y demo automática.

## 16. Identidad visual

Estética: centro de operaciones IoT industrial moderno.

Orientación cromática:

- fondo: azul marino oscuro;
- paneles: azul/gris oscuro;
- telemetría/MQTT: cian;
- normal: verde;
- warning: ámbar;
- alert: rojo;
- offline: rojo/gris.

Tipografía recomendada:

- Inter para interfaz;
- JetBrains Mono opcional para datos numéricos.

Objetivo: comprensión a 2–3 m de distancia, no densidad de dashboard científico.

## 17. Flujo A1 visual

Representar:

```text
ESP32 → MQTT → EMQX → DECISION SERVICE → EMQX → ESP32 → ACTUACIÓN
```

La animación es conceptual y no debe etiquetarse como latencia experimental medida.

En `A1 + B3`, la ruta remota se marca como no disponible. No se mostrarán consecuencias físicas hipotéticas.

## 18. Flujo A2 visual

Representar:

```text
                 ┌→ MQTT → EMQX → MONITOREO
MQ2/MQ5 → ESP32 ┤
                 └→ REGLA LOCAL → ACTUACIÓN
```

En `A2 + B3` simulado, la ruta MQTT se interrumpe y la ruta local permanece activa.

En `A2 + B3` LIVE, el gemelo debe reconocer la pérdida de observabilidad: puede indicar que la arquitectura está diseñada para continuar localmente, pero no afirmar un estado interno actual que ya no puede observar.

## 19. Condiciones de red

### B1 — NORMAL

- ruta MQTT operativa;
- sin impairment visual.

### B2 — DEGRADED

Para la demo puede mostrarse una configuración ilustrativa:

```text
Delay target: 200 ms
Jitter target: 50 ms
Loss target: 10 %
```

Debe rotularse `PARÁMETROS DEMOSTRATIVOS` o equivalente. Los valores experimentales definitivos se fijan después del piloto.

La animación de paquetes puede ralentizarse y perder paquetes de forma visual.

### B3 — OFFLINE

- ruta ESP32 ↔ MQTT/EMQX visualmente cortada;
- A1: ruta de decisión remota no disponible;
- A2 simulado: ruta local permanece activa;
- A2 LIVE: mostrar pérdida de visibilidad/telemetría, sin inventar estado físico.

## 20. Frescura y observabilidad

El frontend no debe tratar un último snapshot congelado como dato actual.

Se implementará:

- edad de última telemetría;
- estado `telemetryFresh`;
- aviso `TELEMETRÍA OBSOLETA`;
- estado `deviceOnline` separado de `brokerConnected`.

El umbral de frescura es un criterio operativo de UI, no un indicador científico. Debe documentarse como tal y quedar configurable.

## 21. Fallos de visualización

### 21.1 Pérdida de WebSocket

Mostrar overlay:

```text
DATOS EN TIEMPO REAL PERDIDOS
Intentando reconectar...
Último dato: hace X s
```

El último estado visible queda atenuado.

### 21.2 Fallo WebGL

Mantener dashboard 2D y mostrar:

```text
VISUALIZACIÓN 3D NO DISPONIBLE
Telemetría del sistema continúa operativa.
```

La aplicación no debe colapsar completamente por un error del canvas.

## 22. Demo automática

Botón principal:

```text
▶ INICIAR DEMOSTRACIÓN
```

Secuencia aproximada:

| Tiempo | Evento |
|---:|---|
| 0 s | A2 + B1 + NORMAL |
| 4 s | evento visual en Cocina 2 |
| 7 s | WARNING |
| 11 s | ALERT |
| 13 s | mitigación lógica activa |
| 17 s | B2 degradada |
| 21 s | B3 offline |
| 25 s | mostrar continuidad Edge simulada |
| 28 s | restaurar red |
| 32 s | volver a NORMAL |

Durante toda la secuencia debe permanecer visible `MODO DEMOSTRACIÓN — DATOS SINTÉTICOS`.

## 23. Guion de exposición de 3 minutos

### 0:00–0:25 — Problema

Explicar pequeños negocios de comida con varios puntos de cocción y nodo IoT central.

### 0:25–0:50 — Gemelo

Mostrar restaurante 3D, sensor, EMQX y telemetría.

### 0:50–1:15 — Evento

Ejecutar transición `NORMAL → WARNING → ALERT`. Explicar que se usan diferencias respecto al baseline y que no se afirman ppm.

### 1:15–1:50 — Edge

Mostrar el lazo local A2 y actuación lógica.

### 1:50–2:20 — Momento principal

Cambiar a B3 y mostrar interrupción MQTT mientras el lazo Edge simulado continúa.

### 2:20–2:40 — Comparación A1

Cambiar a A1 bajo B3 y mostrar la indisponibilidad de la ruta remota. Explicar que el experimento futuro busca cuantificar esta diferencia.

### 2:40–3:00 — Madurez real

Cerrar separando software validado, integración física pendiente y pre-piloto.

## 24. Scripts de ejecución para feria

Se propone crear:

```text
START_EXPOSIS.bat
STOP_EXPOSIS.bat
```

`START_EXPOSIS.bat` debe:

1. comprobar disponibilidad de Docker;
2. levantar/confirmar EMQX, proxy y Decision Service;
3. iniciar Twin Gateway;
4. iniciar Vite;
5. abrir la URL local de la interfaz.

No debe modificar configuraciones experimentales persistentes ni secretos.

`STOP_EXPOSIS.bat` debe cerrar solo los procesos de la demo que corresponda cerrar y dejar un estado predecible.

## 25. Pruebas mínimas

### 25.1 Gateway

Verificar al menos:

- parseo del payload real de telemetría;
- clasificación NORMAL/WARNING/ALERT con vectores frontera;
- A1/A2;
- status online/offline;
- telemetría stale;
- `brokerConnected` separado de `deviceOnline`;
- simulador B1/B2/B3;
- observación de comando A1;
- `physicalMitigation = null` mientras no exista feedback real;
- reconexión MQTT/WebSocket.

### 25.2 Frontend

Verificar al menos:

- render NORMAL;
- render WARNING;
- render ALERT;
- indicador LIVE/SIMULATION;
- indicador stale/offline;
- A1/A2 visualmente diferentes;
- B3 visualmente interrumpe MQTT;
- extractor cambia con mitigación lógica;
- demo automática termina y restaura NORMAL;
- fallback WebSocket;
- fallback WebGL.

### 25.3 Regresión del MEP

Al finalizar la integración, volver a ejecutar la suite original del MEP. El criterio es `0 FAIL`. El gemelo no puede romper firmware, host core, Docker ni integración preexistente.

## 26. Integridad científica y mensajes prohibidos

La interfaz no debe afirmar:

- ppm o concentración absoluta de GLP;
- %LEL;
- “riesgo de explosión X %”;
- “prevención 100 %”;
- radio real de dispersión;
- ventilación física confirmada sin feedback;
- latencia experimental usando una animación conceptual;
- continuidad interna LIVE durante B3 si la telemetría ya no es observable.

Sí puede mostrar:

- raw ADC;
- baseline;
- delta;
- NORMAL/WARNING/ALERT;
- arquitectura A1/A2;
- condición B1/B2/B3;
- mitigación lógica;
- estado MQTT/EMQX;
- datos sintéticos o LIVE claramente identificados.

## 27. Criterios de aceptación funcionales

El MVP se considera listo para EXPOSIS cuando:

- [ ] se ven claramente tres cocinas;
- [ ] se identifica el nodo sensor central;
- [ ] se identifica el extractor;
- [ ] NORMAL/WARNING/ALERT son visualmente inequívocos;
- [ ] A1 y A2 se distinguen visualmente;
- [ ] B1/B2/B3 se distinguen visualmente;
- [ ] B3 corta claramente la ruta MQTT;
- [ ] A2 simulado conserva el camino local;
- [ ] LIVE y SIMULATION nunca se confunden;
- [ ] `physicalMitigation=null` nunca aparece como confirmación física;
- [ ] telemetría obsoleta se señala;
- [ ] pérdida de WebSocket se señala;
- [ ] existe fallback si WebGL falla;
- [ ] demo automática completa sin intervención;
- [ ] interfaz funciona en 1920×1080 y es utilizable en 1366×768;
- [ ] objetivo visual de al menos ~30 FPS en la laptop de demostración;
- [ ] no hay errores visibles durante el recorrido principal;
- [ ] la suite del MEP original permanece con `0 FAIL`.

## 28. Criterios de aceptación de integración

- [ ] Twin Gateway se conecta a EMQX por `127.0.0.1:1884`.
- [ ] gateway recibe telemetría `esp32-01` cuando esté disponible.
- [ ] gateway observa commands/ACK/status sin intervenir en LIVE.
- [ ] simulador utiliza `demo-twin-01`.
- [ ] A1 simulado usa el Decision Service existente cuando EMQX está operativo.
- [ ] A2 simulado no requiere Decision Service para la actuación local sintética.
- [ ] ninguna credencial se hardcodea o versiona.
- [ ] no se modifica firmware únicamente para satisfacer al gemelo.

## 29. Riesgos de implementación

1. **Tiempo de feria:** priorizar escena procedimental y estabilidad sobre realismo.
2. **WebGL/rendimiento:** limitar luces, sombras, partículas y assets externos.
3. **Confusión LIVE vs SIMULATION:** usar badges permanentes, no solo color.
4. **Confusión visual vs evidencia científica:** rotular parámetros/animaciones demostrativas.
5. **B3 LIVE no observable:** nunca afirmar estado interno no medido.
6. **A1 simulada contaminando nodos reales:** usar `demo-twin-01` y no `esp32-01`.
7. **Gateway acoplado al protocolo:** mantener un snapshot normalizado y adaptar MQTT en una sola capa.
8. **Regresión del MEP:** mantener `exposis_twin/` aislado y correr la suite original al cierre.

## 30. Decisiones cerradas

- Escenario: pequeño restaurante con tres puntos de cocción.
- Sensor: un nodo central ESP32 + MQ-2/MQ-5.
- Mitigación visual: extractor/ventilación.
- Frontend: React + Vite + React Three Fiber/Three.js.
- Backend demostrativo: Twin Gateway Python ligero.
- Transporte gateway→frontend: WebSocket.
- Broker: EMQX existente.
- Live path: observación directa a EMQX por host `1884`.
- Experimental ESP32 path: proxy `1883` sin cambios.
- Demo fallback: simulador local identificado explícitamente.
- No Docker adicional para frontend/gateway antes de EXPOSIS salvo necesidad comprobada.
- El gemelo no cambia la metodología científica del paper.

## 31. Estado al aprobar esta especificación

La aprobación de este documento congela el diseño v1.0. Cambios de alcance posteriores —por ejemplo ML, usuarios, base de datos, nube, más sensores o control físico desde la UI— requieren una nueva decisión de diseño y no deben introducirse durante la implementación del MVP de EXPOSIS.
