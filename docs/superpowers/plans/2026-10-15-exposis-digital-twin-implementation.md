# Gemelo Digital EXPOSIS 2026 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir un gemelo digital 3D demostrativo de un pequeño restaurante con tres puntos de cocción, nodo central ESP32 + MQ-2/MQ-5 y ventilación, integrado en modo observador con el MEP existente mediante EMQX/WebSocket y con simulación de respaldo para EXPOSIS 2026.

**Architecture:** El MEP científico permanece intacto. El nuevo subsistema vive bajo `exposis_twin/`: un Twin Gateway Python se conecta en modo observador a EMQX por `127.0.0.1:1884`, normaliza MQTT y transmite snapshots por WebSocket `:8765`; un frontend React/Vite + React Three Fiber presenta la escena 3D y el dashboard. El simulador usa exclusivamente `demo-twin-01`, y el frontend distingue de forma permanente LIVE de SIMULATION.

**Tech Stack:** Python 3.10+, `paho-mqtt==2.1.0`, `asyncio`, `websockets`; React + Vite + TypeScript; Three.js / React Three Fiber / Drei; Vitest + Testing Library; pytest; EMQX existente.

**Spec:** `docs/superpowers/specs/2026-10-15-exposis-digital-twin-design.md`

## Global Constraints

- No modificar `firmware/`, el esquema CSV de 53 columnas, VI/VD, I1–I8 ni el protocolo experimental para satisfacer al gemelo.
- En LIVE, Twin Gateway es estrictamente de solo lectura respecto al ESP32: no publica comandos de control a `esp32-01`.
- El ESP32 experimental conserva `host:1883 -> network-impairment-proxy -> EMQX`; el Twin Gateway usa `127.0.0.1:1884`.
- Simulación usa únicamente `device_id = demo-twin-01`; nunca reutiliza `esp32-01`.
- Regla visual compartida: `NORMAL <150`, `WARNING 150..399`, `ALERT >=400` sobre `max(delta_mq2, delta_mq5)`; rotularla como provisional de pre-piloto.
- `physicalMitigation` permanece `null` mientras no exista feedback físico independiente; la UI debe mostrar `N/D`, nunca confirmación física.
- En B3 LIVE, si deja de existir telemetría observable, mostrar pérdida de observabilidad; no inferir continuidad interna actual del nodo.
- Prohibido mostrar ppm, %LEL, probabilidades de explosión, radio de dispersión real, CFD no validado, “100 % seguro” o latencia experimental derivada de animaciones.
- B2 de demo puede mostrar `delay target 200 ms`, `jitter target 50 ms`, `loss target 10 %`, siempre rotulado como parámetros demostrativos.
- No añadir PostgreSQL, autenticación, ML, Langflow, Gemini, cloud, móvil, reportes ni Docker adicional para frontend/gateway salvo necesidad comprobada y autorización nueva.
- No hardcodear ni versionar credenciales. No leer/imprimir `mep_config_local.h`.
- Baseline de regresión antes del gemelo: `110 passed, 1 skipped, 0 failed` en la suite MEP original.
- Prioridad de feria: estabilidad, claridad visual y reversibilidad por encima de realismo 3D.

## Review Focus

1. **Payload MQTT incompleto/malformado:** el gateway debe rechazarlo o degradarlo de forma segura sin caerse ni inventar datos; Task 1 fija tests de parseo defensivo.
2. **Broker disponible pero nodo sin telemetría:** `brokerConnected`, `deviceOnline` y `telemetryFresh` deben permanecer independientes; Tasks 2 y 4 fijan tests.
3. **B3 LIVE:** el último snapshot no puede seguir aparentando estado actual; `localStateObservable=false` y edad de telemetría visible; Tasks 2, 4 y 7 fijan tests.
4. **Reconexión MQTT/WebSocket:** un corte temporal debe recuperar servicio sin duplicar listeners, clientes o timers; Tasks 2, 4 y 8 fijan tests.
5. **Aislamiento simulador/real:** ninguna acción simulada debe publicar sobre `esp32-01`; `demo-twin-01` es obligatorio; Tasks 2, 3 y 10 fijan tests/integración.

---

## File Structure Locked by This Plan

```text
exposis_twin/
├── README.md
├── START_EXPOSIS.bat
├── STOP_EXPOSIS.bat
├── gateway/
│   ├── requirements.txt
│   ├── twin_state.py            # modelo de dominio, clasificación, frescura
│   ├── mqtt_adapter.py          # suscripción MQTT read-only + normalización de eventos
│   ├── simulator.py             # escenarios sintéticos y demo automática
│   ├── ws_server.py             # broadcaster WebSocket
│   └── twin_gateway.py          # composición/orquestación del gateway
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── types/twin.ts
│       ├── services/websocket.ts
│       ├── store/twinStore.ts
│       ├── scene/
│       │   ├── RestaurantScene.tsx
│       │   ├── CookingStation.tsx
│       │   ├── SensorNode.tsx
│       │   ├── VentilationFan.tsx
│       │   ├── RiskZone.tsx
│       │   ├── AirflowParticles.tsx
│       │   └── SceneErrorBoundary.tsx
│       └── dashboard/
│           ├── SystemStatus.tsx
│           ├── SensorCard.tsx
│           ├── ArchitectureFlow.tsx
│           ├── DemoControls.tsx
│           ├── NetworkStatus.tsx
│           └── LiveDataOverlay.tsx
└── tests/
    ├── gateway/
    │   ├── test_twin_state.py
    │   ├── test_mqtt_adapter.py
    │   ├── test_simulator.py
    │   └── test_ws_server.py
    └── integration/
        └── test_gateway_emqx.py
```

Frontend tests live beside the frontend configuration under `frontend/src/**/*.test.ts(x)` so Vite/Vitest can resolve modules normally.

---

### Task 1: Twin State Domain Model and Safe Normalization

**Files:**
- Create: `exposis_twin/gateway/twin_state.py`
- Create: `exposis_twin/tests/gateway/test_twin_state.py`

**Interfaces:**
- Consumes: raw decoded MQTT dictionaries from Task 2.
- Produces:
  - `RiskLevel = Literal["NORMAL", "WARNING", "ALERT"]`
  - `classify_risk(delta_mq2: float, delta_mq5: float) -> RiskLevel`
  - `normalize_telemetry(payload: Mapping[str, Any], *, source: str) -> TwinSnapshot`
  - `TwinSnapshot.to_dict() -> dict[str, Any]`
  - `TwinSnapshot.with_freshness(now_monotonic: float, stale_after_s: float) -> TwinSnapshot`

- [ ] **Step 1: Write failing threshold tests**

Add tests asserting exact boundaries: `149.999 -> NORMAL`, `150 -> WARNING`, `399.999 -> WARNING`, `400 -> ALERT`, always using the max of both deltas.

- [ ] **Step 2: Run threshold tests and verify RED**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests/gateway/test_twin_state.py -v`
Expected: FAIL because `twin_state` does not exist.

- [ ] **Step 3: Implement `classify_risk` and immutable snapshot model**

`TwinSnapshot` must carry the spec field names: `source`, `deviceId`, `architecture`, `networkCondition`, `brokerConnected`, `deviceOnline`, `telemetryFresh`, `sensors`, `risk`, `actuation`, `network`, `observability`.

- [ ] **Step 4: Write failing normalization and malformed-payload tests**

Assert:
- valid payload normalizes `raw_mq2/raw_mq5/baseline_mq2/baseline_mq5/delta_mq2/delta_mq5`;
- missing required sensor fields raises a domain validation error instead of fabricating zeros;
- `NaN`, infinities and non-numeric deltas are rejected;
- `physicalMitigation is None` by default;
- unsupported `arch_mode` is rejected.

- [ ] **Step 5: Implement minimal defensive normalization and freshness**

`with_freshness` must update only observation fields; stale data sets `telemetryFresh=False` without mutating the last sensor values.

- [ ] **Step 6: Run Task 1 tests GREEN**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests/gateway/test_twin_state.py -q`
Expected: all PASS.

- [ ] **Step 7: Commit Task 1**

```bash
git add exposis_twin/gateway/twin_state.py exposis_twin/tests/gateway/test_twin_state.py
git commit -m "feat: add digital twin state model"
```

**Gate G1 — Domain:** No later task begins until threshold boundaries, malformed payloads, `physicalMitigation=None`, and freshness tests are green.

---

### Task 2: Read-Only MQTT Adapter for LIVE Observation

**Files:**
- Create: `exposis_twin/gateway/mqtt_adapter.py`
- Create: `exposis_twin/tests/gateway/test_mqtt_adapter.py`
- Create: `exposis_twin/gateway/requirements.txt`

**Interfaces:**
- Consumes: Task 1 `normalize_telemetry`, `TwinSnapshot`.
- Produces:
  - `class MqttAdapter`
  - `MqttAdapter.start() -> None`
  - `MqttAdapter.stop() -> None`
  - callback `on_snapshot(snapshot: TwinSnapshot) -> None`
  - callback `on_broker_state(connected: bool) -> None`
  - observed topics exactly `glp/+/telemetry`, `glp/+/status`, `glp/+/command`, `glp/+/ack`.

- [ ] **Step 1: Write failing subscription/read-only tests**

Assert adapter config uses host `127.0.0.1`, port `1884`, paho callback API v2, and subscribes only to the four allowed observation topic families.

- [ ] **Step 2: Write failing safety test prohibiting ESP32 control publication**

Test public API has no control-publish method for LIVE and that incoming callbacks never call `publish()` to `glp/esp32-01/command` or `/config`.

- [ ] **Step 3: Run adapter tests RED**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests/gateway/test_mqtt_adapter.py -v`
Expected: FAIL because adapter does not exist.

- [ ] **Step 4: Implement minimal Paho 2.1 adapter**

Use `CallbackAPIVersion.VERSION2` and `reason_code.is_failure`; do not reintroduce `int(reason_code)`.

- [ ] **Step 5: Add tests for broker/device separation and A1 command observation**

Assert:
- broker connection success does not set `deviceOnline=True` by itself;
- status/telemetry for `esp32-01` updates device observation;
- A1 `SET_RISK_STATE` command is observed and reflected in UI state metadata but not republished;
- ACK is observable without acting on it;
- messages from unrelated malformed topics are ignored safely.

- [ ] **Step 6: Add B3 LIVE observability test**

After telemetry timeout, assert `telemetryFresh=False` and `localStateObservable=False`, while broker can remain connected through `1884`.

- [ ] **Step 7: Run Task 2 tests GREEN**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests/gateway/test_mqtt_adapter.py -q`
Expected: all PASS.

- [ ] **Step 8: Commit Task 2**

```bash
git add exposis_twin/gateway/mqtt_adapter.py exposis_twin/gateway/requirements.txt exposis_twin/tests/gateway/test_mqtt_adapter.py
git commit -m "feat: add read only mqtt twin adapter"
```

**Gate G2 — LIVE safety:** Proof required that the adapter connects via `1884`, never publishes control to `esp32-01`, and B3 LIVE becomes unobservable instead of inferred.

---

### Task 3: Deterministic Simulator and Automatic Demo Sequence

**Files:**
- Create: `exposis_twin/gateway/simulator.py`
- Create: `exposis_twin/tests/gateway/test_simulator.py`

**Interfaces:**
- Consumes: Task 1 `TwinSnapshot`, `classify_risk`.
- Produces:
  - `class TwinSimulator`
  - `TwinSimulator.set_architecture(value: Literal["A1_CENTRALIZED", "A2_EDGE"])`
  - `TwinSimulator.set_network(value: Literal["B1", "B2", "B3"])`
  - `TwinSimulator.set_scenario(value: Literal["NORMAL", "WARNING", "ALERT"])`
  - `TwinSimulator.snapshot() -> TwinSnapshot`
  - `async TwinSimulator.auto_demo() -> AsyncIterator[TwinSnapshot]`
  - synthetic `device_id` fixed to `demo-twin-01`.

- [ ] **Step 1: Write failing simulator identity tests**

Assert every simulated snapshot is `source="SIMULATION"` and `deviceId="demo-twin-01"`; no path can set `esp32-01`.

- [ ] **Step 2: Write failing scenario tests**

Assert NORMAL/WARNING/ALERT generate deltas inside the correct provisional bands and `physicalMitigation=None` always.

- [ ] **Step 3: Write failing A1/A2 + B1/B2/B3 semantics tests**

Assert:
- B2 carries target values `200/50/10` and a demonstrative flag/label;
- A2+B3+ALERT keeps simulated local logical mitigation true and local state observable;
- A1+B3 marks remote decision route unavailable rather than claiming a physical consequence.

- [ ] **Step 4: Run simulator tests RED**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests/gateway/test_simulator.py -v`
Expected: FAIL because simulator does not exist.

- [ ] **Step 5: Implement deterministic simulator**

Use explicit scenario values, not random risk transitions, so the fair demo is repeatable.

- [ ] **Step 6: Add automatic-demo timing/state-order test with a virtual/shortened clock**

Assert ordered phases: A2+B1+NORMAL -> event source kitchen 2 -> WARNING -> ALERT -> logical mitigation -> B2 -> B3 -> Edge continuity message -> B1 restore -> NORMAL. Tests must not sleep 32 real seconds.

- [ ] **Step 7: Run Task 3 tests GREEN**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests/gateway/test_simulator.py -q`
Expected: all PASS.

- [ ] **Step 8: Commit Task 3**

```bash
git add exposis_twin/gateway/simulator.py exposis_twin/tests/gateway/test_simulator.py
git commit -m "feat: add exposis digital twin simulator"
```

**Gate G3 — Simulation isolation:** demo must be deterministic, visibly synthetic, confined to `demo-twin-01`, and must never assert physical feedback.

---

### Task 4: WebSocket Broadcaster and Gateway Composition

**Files:**
- Create: `exposis_twin/gateway/ws_server.py`
- Create: `exposis_twin/gateway/twin_gateway.py`
- Create: `exposis_twin/tests/gateway/test_ws_server.py`

**Interfaces:**
- Consumes: `MqttAdapter`, `TwinSimulator`, `TwinSnapshot.to_dict()`.
- Produces:
  - `class TwinWebSocketServer(host: str="127.0.0.1", port: int=8765)`
  - `async broadcast(snapshot: TwinSnapshot) -> None`
  - `async run_gateway(mode: Literal["LIVE", "SIMULATION"]) -> None`
  - accepted frontend control messages only for simulation/camera-independent demo state; LIVE control requests that would alter sensor/risk are rejected.

- [ ] **Step 1: Write failing WebSocket snapshot contract test**

Connect a test client and assert JSON emitted exactly carries the normalized top-level keys from the spec.

- [ ] **Step 2: Write failing disconnect/reconnect and duplicate-client test**

Disconnect and reconnect a client; assert broadcaster remains alive and one snapshot is delivered once per connected client.

- [ ] **Step 3: Write failing LIVE control rejection test**

A message requesting `setScenario=ALERT` while mode is LIVE must return/emit a rejection and must not touch MQTT publishing.

- [ ] **Step 4: Run WS tests RED**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests/gateway/test_ws_server.py -v`
Expected: FAIL.

- [ ] **Step 5: Implement minimal server and composition root**

Keep MQTT adapter, simulator and WebSocket server independently testable. Do not put business rules in `twin_gateway.py`.

- [ ] **Step 6: Add freshness ticker test**

Without new LIVE telemetry, server must emit/derive stale observability updates instead of indefinitely replaying the last snapshot as current.

- [ ] **Step 7: Run all gateway unit tests GREEN**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests/gateway -q`
Expected: all PASS.

- [ ] **Step 8: Commit Task 4**

```bash
git add exposis_twin/gateway/ws_server.py exposis_twin/gateway/twin_gateway.py exposis_twin/tests/gateway/test_ws_server.py
git commit -m "feat: add digital twin websocket gateway"
```

**Gate G4 — Gateway contract:** browser transport can fail/reconnect independently, LIVE cannot synthesize risk, and stale telemetry is explicit.

---

### Task 5: Frontend Scaffold, Typed Contract, Store, and WebSocket Client

**Files:**
- Create: `exposis_twin/frontend/package.json`
- Create: `exposis_twin/frontend/vite.config.ts`
- Create: `exposis_twin/frontend/tsconfig.json`
- Create: `exposis_twin/frontend/index.html`
- Create: `exposis_twin/frontend/src/main.tsx`
- Create: `exposis_twin/frontend/src/App.tsx`
- Create: `exposis_twin/frontend/src/types/twin.ts`
- Create: `exposis_twin/frontend/src/store/twinStore.ts`
- Create: `exposis_twin/frontend/src/services/websocket.ts`
- Test: `exposis_twin/frontend/src/services/websocket.test.ts`
- Test: `exposis_twin/frontend/src/store/twinStore.test.ts`

**Interfaces:**
- Consumes: Task 4 snapshot JSON over `ws://127.0.0.1:8765`.
- Produces:
  - TypeScript `TwinSnapshot` matching gateway field names exactly.
  - store actions `applySnapshot`, `setWsConnected`, `setViewMode`, `resetDemoUi`.
  - reconnecting WebSocket client with bounded retry/backoff and no duplicate sockets.

- [ ] **Step 1: Scaffold Vite React TypeScript with minimal dependencies**

Dependencies limited to React, Vite, TypeScript, `three`, `@react-three/fiber`, `@react-three/drei`, optional Zustand, Vitest, Testing Library. No UI framework is required unless already justified.

- [ ] **Step 2: Write failing TypeScript/store contract tests**

Assert LIVE/SIMULATION, `physicalMitigation:null`, B1/B2/B3 and observability fields are preserved exactly.

- [ ] **Step 3: Run frontend unit tests RED**

Run from `exposis_twin/frontend`: `npm test -- --run`
Expected: FAIL until types/store/client exist.

- [ ] **Step 4: Implement typed store and WebSocket client**

On socket loss, set real-time connection false but retain last snapshot for dimmed fallback display.

- [ ] **Step 5: Add reconnect test**

Assert one reconnect loop, no duplicate event handlers, and a recovered socket returns status to connected.

- [ ] **Step 6: Run Task 5 tests GREEN and typecheck**

Run: `npm test -- --run`
Run: `npm run build`
Expected: PASS; TypeScript build succeeds.

- [ ] **Step 7: Commit Task 5**

```bash
git add exposis_twin/frontend
git commit -m "feat: scaffold exposis twin frontend"
```

**Gate G5 — Frontend data integrity:** frontend contract matches gateway, disconnect never masquerades as live data, and build is clean.

---

### Task 6: Procedural Restaurant 3D Scene and Cameras

**Files:**
- Create: `exposis_twin/frontend/src/scene/RestaurantScene.tsx`
- Create: `exposis_twin/frontend/src/scene/CookingStation.tsx`
- Create: `exposis_twin/frontend/src/scene/SensorNode.tsx`
- Create: `exposis_twin/frontend/src/scene/VentilationFan.tsx`
- Create: `exposis_twin/frontend/src/scene/RiskZone.tsx`
- Create: `exposis_twin/frontend/src/scene/AirflowParticles.tsx`
- Create: `exposis_twin/frontend/src/scene/SceneErrorBoundary.tsx`
- Test: component tests under `exposis_twin/frontend/src/scene/*.test.tsx`

**Interfaces:**
- Consumes: typed `TwinSnapshot`, camera mode `GENERAL|COCINAS|SENSOR`, synthetic event source.
- Produces: 3D scene with three cooking stations, one central sensor node, extractor, risk visualization, logical mitigation animation, three camera presets, WebGL fallback boundary.

- [ ] **Step 1: Write failing structural render tests**

Using mocked R3F canvas primitives where needed, assert exactly three cooking-station labels, one sensor node and one extractor are represented.

- [ ] **Step 2: Implement low-cost procedural scene**

Use primitives/materials first. No external GLTF/4K textures unless proven necessary after functional completion.

- [ ] **Step 3: Write failing visual-state logic tests**

Assert NORMAL/WARNING/ALERT map to distinct semantic classes/props; `logicalMitigation=true` starts fan animation; `physicalMitigation=null` does not render “physical confirmed”.

- [ ] **Step 4: Implement risk zone, particles, fan and source-on-kitchen-2 behavior**

Particles are explicitly decorative; no CFD language in component copy.

- [ ] **Step 5: Write and implement camera preset tests**

Only `GENERAL`, `COCINAS`, `SENSOR` are supported.

- [ ] **Step 6: Add WebGL fallback test**

If scene throws, dashboard remains and fallback text is `VISUALIZACIÓN 3D NO DISPONIBLE`.

- [ ] **Step 7: Run tests/build GREEN**

Run: `npm test -- --run`
Run: `npm run build`
Expected: PASS.

- [ ] **Step 8: Commit Task 6**

```bash
git add exposis_twin/frontend/src/scene
git commit -m "feat: add restaurant digital twin scene"
```

**Gate G6 — 3D scene:** three cookers/sensor/extractor visible, three cameras work, risk states are legible, no scientific overclaim is rendered.

---

### Task 7: Operational Dashboard, Architecture Flow, Network State, and Scientific Labels

**Files:**
- Create: `exposis_twin/frontend/src/dashboard/SystemStatus.tsx`
- Create: `exposis_twin/frontend/src/dashboard/SensorCard.tsx`
- Create: `exposis_twin/frontend/src/dashboard/ArchitectureFlow.tsx`
- Create: `exposis_twin/frontend/src/dashboard/NetworkStatus.tsx`
- Create: `exposis_twin/frontend/src/dashboard/LiveDataOverlay.tsx`
- Test: `exposis_twin/frontend/src/dashboard/*.test.tsx`
- Modify: `exposis_twin/frontend/src/App.tsx`

**Interfaces:**
- Consumes: `TwinSnapshot`, websocket status.
- Produces: 16:9 single-screen dashboard, permanent LIVE/SIMULATION badge, sensor cards, A1/A2 conceptual flow, B1/B2/B3 display, stale/offline overlay and physical mitigation N/D labeling.

- [ ] **Step 1: Write failing status/badge tests**

Assert:
- SIMULATION renders `MODO DEMOSTRACIÓN — DATOS SINTÉTICOS` permanently;
- LIVE renders `LIVE — ESP32-01`;
- the two cannot render simultaneously.

- [ ] **Step 2: Write failing scientific-copy tests**

Assert UI contains provisional threshold label and contains none of forbidden tokens/copy such as `ppm`, `%LEL`, `riesgo de explosión %`, `100 % seguro` in operational components.

- [ ] **Step 3: Implement dashboard layout and sensor cards**

Render raw ADC, baseline and delta only; use risk state as the dominant card.

- [ ] **Step 4: Write failing architecture/network tests**

Assert A1 flow includes EMQX + Decision Service; A2 flow highlights local rule/action; B3 breaks MQTT path; A2 LIVE+B3 shows lost observability rather than “mitigation confirmed”.

- [ ] **Step 5: Implement ArchitectureFlow and NetworkStatus**

B2 values must be explicitly marked `PARÁMETROS DEMOSTRATIVOS`.

- [ ] **Step 6: Add stale/WebSocket-loss overlay tests and implementation**

`DATOS EN TIEMPO REAL PERDIDOS`, reconnection copy and last-data age must display when appropriate.

- [ ] **Step 7: Run tests/build GREEN**

Run: `npm test -- --run`
Run: `npm run build`
Expected: PASS.

- [ ] **Step 8: Commit Task 7**

```bash
git add exposis_twin/frontend/src/dashboard exposis_twin/frontend/src/App.tsx
git commit -m "feat: add exposis operational twin dashboard"
```

**Gate G7 — Scientific honesty UI:** LIVE/SIM badges are unmistakable, B3 LIVE loss is honest, forbidden claims absent, B2 clearly demonstrative.

---

### Task 8: Demo Controls and Automatic Fair Sequence

**Files:**
- Create: `exposis_twin/frontend/src/dashboard/DemoControls.tsx`
- Test: `exposis_twin/frontend/src/dashboard/DemoControls.test.tsx`
- Modify: `exposis_twin/frontend/src/App.tsx`
- Modify if needed: `exposis_twin/gateway/ws_server.py`

**Interfaces:**
- Consumes: gateway control channel in SIMULATION; store state.
- Produces controls for A1/A2, B1/B2/B3, NORMAL/WARNING/ALERT, GENERAL/COCINAS/SENSOR, start demo, reset. LIVE disables synthetic risk/scenario controls.

- [ ] **Step 1: Write failing control-availability tests**

Assert scenario/network/architecture demo controls work in SIMULATION and synthetic sensor/risk controls are disabled in LIVE.

- [ ] **Step 2: Implement control messages with allowlist**

Frontend sends only documented control verbs; gateway rejects anything else.

- [ ] **Step 3: Write failing automatic-demo end-state test**

Use fake timers. Assert sequence reaches WARNING, ALERT, B2, B3, restores B1 and ends NORMAL with simulation badge still visible.

- [ ] **Step 4: Implement automatic demo trigger/status**

Do not encode scientific timing claims into copy. The 32 s schedule is presentation choreography only.

- [ ] **Step 5: Write reconnect-during-demo test**

A WebSocket reconnect must not spawn a duplicate demo sequence.

- [ ] **Step 6: Run frontend + gateway tests GREEN**

Run: `npm test -- --run`
Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests/gateway -q`
Expected: PASS.

- [ ] **Step 7: Commit Task 8**

```bash
git add exposis_twin/frontend/src/dashboard/DemoControls.tsx exposis_twin/frontend/src/App.tsx exposis_twin/gateway exposis_twin/frontend/src/dashboard/DemoControls.test.tsx
git commit -m "feat: add exposis automatic demo controls"
```

**Gate G8 — Demo choreography:** automatic sequence is repeatable, recoverable and cannot accidentally become a LIVE control channel.

---

### Task 9: Real EMQX Integration Test and A1 Demo Path

**Files:**
- Create: `exposis_twin/tests/integration/test_gateway_emqx.py`
- Modify only if a proven gap exists: `exposis_twin/gateway/mqtt_adapter.py`, `simulator.py`, `twin_gateway.py`

**Interfaces:**
- Consumes: running EMQX on `127.0.0.1:1884` and existing `mep_decision_service`.
- Produces: proof that gateway receives MQTT and that `demo-twin-01` A1 telemetry can traverse the existing Decision Service without affecting `esp32-01`.

- [ ] **Step 1: Ensure Docker stack is healthy before integration test**

Run: `docker compose -f docker\docker-compose.yml ps`
Expected: `mep_emqx` healthy; proxy and decision service up.

- [ ] **Step 2: Write/execute live EMQX smoke integration test**

Publish synthetic telemetry only under `glp/demo-twin-01/telemetry`; assert gateway receives normalized snapshot through direct EMQX `1884`.

- [ ] **Step 3: Verify A1 Decision Service path**

Send `arch_mode=A1_CENTRALIZED` synthetic telemetry for `demo-twin-01` with ALERT delta and observe `glp/demo-twin-01/command` from existing Decision Service. Assert target device remains `demo-twin-01`.

- [ ] **Step 4: Verify no `esp32-01` demo publication**

Capture/inspect test publisher topic list; assert zero demo messages sent to any `glp/esp32-01/*` topic.

- [ ] **Step 5: Run gateway unit + integration tests GREEN**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests -q`
Expected: PASS or an explicitly hardware-independent skip only when Docker stack is unavailable; no false PASS.

- [ ] **Step 6: Commit Task 9**

```bash
git add exposis_twin/tests/integration exposis_twin/gateway
git commit -m "test: validate twin gateway with emqx"
```

**Gate G9 — Real integration:** direct `1884` observation works, A1 demo traverses real Decision Service, and namespace isolation is evidenced.

---

### Task 10: Fair Run Scripts, Documentation, Regression, and Acceptance Walkthrough

**Files:**
- Create: `exposis_twin/START_EXPOSIS.bat`
- Create: `exposis_twin/STOP_EXPOSIS.bat`
- Create: `exposis_twin/README.md`
- Modify if required for ignore-only local artifacts: `.gitignore`

**Interfaces:**
- Consumes: completed gateway/frontend and existing Docker stack.
- Produces: deterministic local fair startup/shutdown and operator runbook.

- [ ] **Step 1: Write README runbook before scripts**

Document prerequisites, ports `1883/1884/18083/8765/5173`, LIVE vs SIMULATION, three-minute fair script, scientific disclaimers, troubleshooting and manual fallback.

- [ ] **Step 2: Implement `START_EXPOSIS.bat` defensively**

It must check Docker availability, compose stack state, start gateway, start Vite, wait/check ports and open browser only after services respond. It must not extract secrets or edit experimental config.

- [ ] **Step 3: Implement `STOP_EXPOSIS.bat`**

Stop only demo-owned gateway/frontend processes; do not blindly destroy Docker volumes or wipe EMQX state. If it optionally stops compose, make that an explicit documented switch, not default destructive behavior.

- [ ] **Step 4: Verify startup twice for idempotency**

Second run must not create duplicate gateway/Vite processes or port conflicts.

- [ ] **Step 5: Run complete gateway tests**

Run: `\.\.venv\Scripts\python.exe -m pytest exposis_twin/tests -q`
Expected: 0 FAIL.

- [ ] **Step 6: Run complete frontend tests/build**

From `exposis_twin/frontend`:
- `npm test -- --run`
- `npm run build`
Expected: 0 FAIL; build success.

- [ ] **Step 7: Run original MEP regression suite**

Run:
`\.\.venv\Scripts\python.exe -m pytest host/tests docker/tests firmware/tests_static integration/tests scripts/tests -q`
Expected baseline: `110 passed, 1 skipped, 0 failed` unless legitimate new MEP tests were added; any change must be explained.

- [ ] **Step 8: Re-run firmware compile without flashing**

Run: `\.\.venv\Scripts\pio.exe run -d firmware -e esp32dev`
Expected: SUCCESS; no new firmware change is expected from twin implementation.

- [ ] **Step 9: Execute fair acceptance walkthrough manually**

Check all spec acceptance items, especially:
- three cookers/sensor/extractor visible;
- NORMAL/WARNING/ALERT distinct;
- A1/A2 distinct;
- B1/B2/B3 distinct;
- B3 simulation keeps A2 local path only;
- B3 LIVE shows lost observability;
- SIMULATION/LIVE badges permanent;
- physical mitigation stays N/D;
- WebSocket and WebGL fallbacks readable;
- 1920×1080 and 1366×768 usable;
- visual target approximately >=30 FPS on fair laptop.

- [ ] **Step 10: Check security and repository hygiene**

Run:
- `git status`
- `git diff --check`
- `git grep -n -I -E "(password|secret|token|key=clear)" -- exposis_twin` with manual review to distinguish docs from secrets.
- verify no `mep_config_local.h`, `.env`, node_modules, build output or credentials are tracked.

- [ ] **Step 11: Commit Task 10**

```bash
git add exposis_twin .gitignore
git commit -m "feat: finalize exposis digital twin demo"
```

**Gate G10 — Release candidate:** gateway/frontend/integration tests green, firmware still compiles, original MEP regression is 0 FAIL, demo walkthrough passes, no secrets tracked.

---

## Final Verification Gate — EXPOSIS READY

Do not claim `EXPOSIS READY` unless every item below has evidence:

1. `git status` clean on the implementation branch.
2. Original MEP: `110 passed, 1 skipped, 0 failed` or explained equivalent with 0 FAIL.
3. Firmware compile: SUCCESS with the existing ESP32 environment.
4. Gateway tests: 0 FAIL.
5. Frontend tests: 0 FAIL.
6. Frontend production build: SUCCESS.
7. EMQX real integration through `127.0.0.1:1884`: PASS.
8. A1 demo path produces command for `demo-twin-01`: PASS.
9. No demo publication/control reaches `esp32-01`: PASS.
10. B3 LIVE: lost observability displayed; no fabricated internal state.
11. `physicalMitigation=null` visibly renders as `N/D`.
12. Automatic demo starts, completes, restores B1/NORMAL and can run a second time.
13. WebSocket-loss overlay verified.
14. WebGL fallback verified.
15. Manual 1920×1080 and 1366×768 check complete.
16. Approximately >=30 FPS on the fair laptop during the main view.
17. No credentials/secrets tracked or printed.

## Stop Conditions

Stop immediately and report before continuing if any of these occurs:

- a proposed fix requires modifying firmware solely for the twin;
- a demo action would publish control to `esp32-01`;
- a test would require real GLP release;
- `physicalMitigation` would need to be fabricated;
- B3 LIVE cannot distinguish stale/unobservable data;
- original MEP tests regress;
- existing Docker/EMQX behavior must be changed incompatibly;
- a dependency/version conflict requires broad repo upgrades;
- a secret appears in tracked files or logs;
- a new scope item (ML/auth/database/cloud/CFD) is proposed.

## Suggested Commit Sequence

1. `feat: add digital twin state model`
2. `feat: add read only mqtt twin adapter`
3. `feat: add exposis digital twin simulator`
4. `feat: add digital twin websocket gateway`
5. `feat: scaffold exposis twin frontend`
6. `feat: add restaurant digital twin scene`
7. `feat: add exposis operational twin dashboard`
8. `feat: add exposis automatic demo controls`
9. `test: validate twin gateway with emqx`
10. `feat: finalize exposis digital twin demo`

## Self-Review Result

- **Spec coverage:** all scope, exclusions, MQTT/WebSocket contracts, LIVE/SIMULATION, A1/A2, B1/B2/B3, observability, 3D, dashboard, auto-demo, fallbacks, startup scripts, testing, scientific wording and regression requirements map to Tasks 1–10.
- **Type consistency:** gateway uses one normalized `TwinSnapshot`; TypeScript mirrors the same field names; simulator and LIVE adapter converge at the same snapshot contract.
- **Safety:** LIVE read-only behavior and namespace isolation are explicit gates, not implicit assumptions.
- **Review Focus:** malformed input, stale telemetry, B3 LIVE, reconnect behavior and simulation isolation each have a dedicated test owner.
- **Proportion:** plan specifies interfaces/tests/gates but leaves implementation bodies to the executor.
