# MEP GLP ESP32 Firmware Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement ESP32 firmware supporting the eight-state experimental lifecycle, A1/A2 architectural modes, monotonic trial timestamps, local safety outputs and non-blocking MQTT communication.

**Architecture:** Core 1 owns sensing, state machine, rule evaluation and outputs. Core 0 owns Wi-Fi/MQTT and queues. A2 never waits on MQTT to classify or actuate. A1 publishes sensor deltas and only changes risk state from validated central commands. Shared rule vectors are mirrored from host tests for parity.

**Tech Stack:** PlatformIO + Arduino framework for ESP32-WROOM-32, ArduinoJson, PubSubClient, FreeRTOS queues/tasks, `esp_timer_get_time()`.

**Spec:** `docs/superpowers/specs/2026-10-15-mep-glp-prepiloto-design.md`

## Global Constraints

- Pin map is frozen exactly as in the spec.
- A1 and A2 use identical threshold semantics.
- `STIMULUS_SYNC` only records an externally generated safe trial trigger; firmware does not automate hazardous gas release.
- MQTT reconnect logic must not execute on the critical sensing/actuation task.
- A2 rejects `MITIGATION_OFF/FAN_OFF` while ALERT and emits ACK `REJECTED/ACTIVE_ALERT`.
- A1 must retain the same elementary safety guard against unsafe OFF commands so the baseline is not intentionally unsafe; A1/A2 differ in critical decision location, not basic command validation.
- Before fan hardware exists, GPIO26 can represent logical mitigation but physical confirmation is NA.

## Review Focus

1. Wi-Fi/MQTT outage must not stall Core 1 or delay A2 actuation.
2. ISR must do only minimal timestamp/flag work; no Serial/MQTT from ISR.
3. Shared state between tasks/ISR must be synchronized safely.
4. A1 command sequence must match current trial/device and reject stale commands.
5. Warmup/baseline/washout transitions must not allow a trial to start from an unstable baseline.

---

### Task 1: PlatformIO project and pure risk/state helpers

**Files:**
- Create: `firmware/platformio.ini`
- Create: `firmware/include/protocol.h`
- Create: `firmware/src/protocol.cpp`
- Create: `firmware/test/test_protocol/test_main.cpp`

**Interfaces:**
- Produces: enums `ArchMode`, `FsmState`, `RiskLevel`; `computeRiskFromDeltas(float,float)`; frozen pin constants.

- [ ] **Step 1: Write failing embedded unit tests for threshold boundaries and pin constants**

Use the same boundary vectors as host Task 1.

- [ ] **Step 2: Run tests and verify failure**

Run: `pio test -d firmware -e native`
Expected: FAIL because helpers are missing.

- [ ] **Step 3: Implement protocol helpers**

Keep the decision function pure and deterministic.

- [ ] **Step 4: Run tests**

Run: `pio test -d firmware -e native`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add firmware
git commit -m "feat: add ESP32 protocol and risk helpers"
```

### Task 2: Trial timing and output controller

**Files:**
- Create: `firmware/include/trial_timing.h`
- Create: `firmware/src/trial_timing.cpp`
- Create: `firmware/include/outputs.h`
- Create: `firmware/src/outputs.cpp`
- Create: `firmware/test/test_trial_logic/test_main.cpp`

**Interfaces:**
- Produces: `TrialTimestamps`, `recordStimulus()`, `recordThreshold()`, `recordDecision()`, `recordActuation()`, `applyRiskOutputs(RiskLevel)`.

- [ ] **Step 1: Write failing tests for one-shot timestamps and output policy**

Assert timestamps are only set once per trial and logical mitigation is active only on ALERT.

- [ ] **Step 2: Run native tests and verify failure**

Run: `pio test -d firmware -e native`
Expected: FAIL.

- [ ] **Step 3: Implement timing/output modules**

Hardware access is abstracted behind wrappers so native tests do not need GPIO.

- [ ] **Step 4: Run tests**

Run: `pio test -d firmware -e native`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add firmware/include firmware/src firmware/test
git commit -m "feat: add trial timing and output control"
```

### Task 3: Eight-state trial state machine and baseline lifecycle

**Files:**
- Create: `firmware/include/trial_fsm.h`
- Create: `firmware/src/trial_fsm.cpp`
- Create: `firmware/test/test_fsm/test_main.cpp`

**Interfaces:**
- Produces: `TrialFsm::handle(event)` with BOOT, WARMUP, BASELINE_ACQUIRE, READY, TRIAL_ACTIVE, ALERT_ACTIVE, WASHOUT, FAULT.

- [ ] **Step 1: Write failing transition-table tests**

Assert illegal transitions are rejected and ALERT leads to WASHOUT/reset flow only through explicit completion.

- [ ] **Step 2: Run native tests and verify failure**

Run: `pio test -d firmware -e native`
Expected: FAIL.

- [ ] **Step 3: Implement minimal deterministic FSM**

Do not freeze pilot-derived `k`/window values here; expose them as configuration fields with provisional defaults.

- [ ] **Step 4: Add baseline/washout guard tests**

READY cannot be entered unless baseline stability is verified.

- [ ] **Step 5: Run tests**

Run: `pio test -d firmware -e native`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add firmware
git commit -m "feat: add experimental trial state machine"
```

### Task 4: Dual-core sensing and communications architecture

**Files:**
- Create: `firmware/include/mqtt_transport.h`
- Create: `firmware/src/mqtt_transport.cpp`
- Create: `firmware/src/main.cpp`
- Modify: `firmware/platformio.ini`

**Interfaces:**
- Consumes: protocol, timing, outputs and FSM modules.
- Produces: Core 1 sensor/control task, Core 0 communication task, FreeRTOS queues for telemetry/commands/acks.

- [ ] **Step 1: Add compile-time interface tests/mocks for command validation**

Assert stale sequence, wrong device/trial and malformed commands are rejected; valid `SET_RISK_STATE` is accepted only in A1.

- [ ] **Step 2: Implement communication task with bounded reconnect attempts**

No blocking reconnect loop may run on Core 1. Queue operations from Core 1 must be non-blocking or bounded below the sampling deadline.

- [ ] **Step 3: Implement sensing/control task**

A2 evaluates local rules and actuates directly; A1 publishes telemetry and waits asynchronously for validated central state commands.

- [ ] **Step 4: Implement unsafe-command guard symmetrically**

While ALERT, both modes reject remote mitigation-off commands and emit ACK `REJECTED/ACTIVE_ALERT`.

- [ ] **Step 5: Build firmware**

Run: `pio run -d firmware -e esp32dev`
Expected: SUCCESS.

- [ ] **Step 6: Commit**

```bash
git add firmware
git commit -m "feat: add nonblocking A1 A2 ESP32 firmware"
```

### Task 5: Structured serial/MQTT trial events

**Files:**
- Create: `firmware/include/event_log.h`
- Create: `firmware/src/event_log.cpp`
- Test: `firmware/test/test_event_log/test_main.cpp`

**Interfaces:**
- Produces JSON events `TRIAL_STATE`, `TRIAL_SUMMARY`, `FAULT`, `ACK` with trial/device/sequence identity and raw monotonic timestamps.

- [ ] **Step 1: Write failing serialization tests for required fields**

Assert no ppm fields exist and `I4_physical_mitigation` is serialized as NA/unavailable before feedback hardware.

- [ ] **Step 2: Implement fixed-schema event serialization**

Do not compute host-derived I8 in firmware.

- [ ] **Step 3: Run native tests and firmware build**

Run: `pio test -d firmware -e native && pio run -d firmware -e esp32dev`
Expected: PASS/SUCCESS.

- [ ] **Step 4: Commit**

```bash
git add firmware
git commit -m "feat: add structured experimental event logging"
```
