# MEP GLP Host Core Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the shared host-side rule semantics, A1 decision service, frozen trial schema, metric computation and audited CSV writer.

**Architecture:** Pure Python modules hold shared constants/schema and metric logic. The MQTT decision service is a thin adapter around the same rule vectors expected by firmware. The orchestrator owns trial identity, exclusions and I8 host timing, but never fabricates missing ESP32 timestamps.

**Tech Stack:** Python 3.11, paho-mqtt 2.1.0, pytest, csv/json/dataclasses/enum from stdlib.

**Spec:** `docs/superpowers/specs/2026-10-15-mep-glp-prepiloto-design.md`

## Global Constraints

- Risk levels: `NORMAL`, `WARNING`, `ALERT`.
- Thresholds: `<150`, `150..399`, `>=400` over max delta.
- CSV columns are frozen at 53 fields from the approved pre-pilot schema.
- Exclusion codes are exactly ERR_01..ERR_06 from the spec plus `NONE` for valid trials.
- Missing/invalid timing yields `None`/empty CSV, never sentinel milliseconds.
- `I4_physical_mitigation` remains `NA` until physical feedback is implemented.

## Review Focus

1. Malformed telemetry must be rejected without publishing a command.
2. A2 telemetry must never cause A1 decision service actuation.
3. Duplicate/out-of-order `seq` values must not generate duplicate A1 commands.
4. Missing timing must not produce negative or fabricated I1/I2/I8 values.
5. Invalid exclusion codes must be rejected by the writer.

---

### Task 1: Shared protocol and deterministic risk rules

**Files:**
- Create: `host/mep_protocol.py`
- Test: `host/tests/test_protocol.py`

**Interfaces:**
- Produces: `RiskLevel`, `ArchitectureMode`, `evaluate_risk(delta_mq2: float, delta_mq5: float) -> RiskLevel`, topic builders, QoS constants, exclusion enum.

- [ ] **Step 1: Write failing rule-boundary tests**

Assert exact outputs for max deltas `149.999`, `150`, `399.999`, `400`, including cases where MQ-5 rather than MQ-2 is the maximum.

- [ ] **Step 2: Run the protocol test and verify failure**

Run: `python -m pytest host/tests/test_protocol.py -v`
Expected: FAIL because `host.mep_protocol` does not exist.

- [ ] **Step 3: Implement protocol enums/constants and `evaluate_risk`**

Use exactly `WARNING=150.0`, `ALERT=400.0`, topic prefix `glp/<device_id>/...`, telemetry QoS 0 and command/ack QoS 1.

- [ ] **Step 4: Add tests for topic/QoS/exclusion constants**

Assert the six exclusion codes are exact and no extra invalidation code is accepted.

- [ ] **Step 5: Run tests**

Run: `python -m pytest host/tests/test_protocol.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add host/mep_protocol.py host/tests/test_protocol.py
git commit -m "feat: add shared MEP protocol rules"
```

### Task 2: A1 central decision service core

**Files:**
- Create: `host/decision_service.py`
- Test: `host/tests/test_decision_service.py`

**Interfaces:**
- Consumes: `evaluate_risk`, topic builders and enums from Task 1.
- Produces: `parse_telemetry(payload: bytes) -> Telemetry | None`, `DecisionEngine.handle(device_id: str, telemetry: Telemetry) -> Command | None`.

- [ ] **Step 1: Write failing tests for A1/A2 filtering and malformed telemetry**

Assertions: valid A1 telemetry returns a command on state transition; valid A2 telemetry returns `None`; malformed/missing deltas return `None`.

- [ ] **Step 2: Run tests and verify failure**

Run: `python -m pytest host/tests/test_decision_service.py -v`
Expected: FAIL because the service core is missing.

- [ ] **Step 3: Implement telemetry validation and decision engine**

The engine must use Task 1 rules, track last state and last accepted sequence per device, and ignore duplicate/out-of-order sequence IDs.

- [ ] **Step 4: Add duplicate-sequence and boundary-vector tests**

Use the same rule vectors as Task 1 to prove backend parity.

- [ ] **Step 5: Run tests**

Run: `python -m pytest host/tests/test_decision_service.py -v`
Expected: PASS.

- [ ] **Step 6: Add MQTT adapter entry point**

Implement `main()` with paho-mqtt 2.1.0 callback API, subscribe `glp/+/telemetry`, and publish `SET_RISK_STATE` commands at QoS 1 only from validated A1 telemetry.

- [ ] **Step 7: Commit**

```bash
git add host/decision_service.py host/tests/test_decision_service.py
git commit -m "feat: add A1 central decision service"
```

### Task 3: Frozen trial schema and metric computation

**Files:**
- Create: `host/trial_schema.py`
- Create: `host/metrics.py`
- Test: `host/tests/test_metrics.py`
- Test: `host/tests/test_trial_schema.py`

**Interfaces:**
- Produces: `TrialRecord`, `compute_esp_metrics(timestamps, tmax_ms)`, `compute_i8(t0_ns, t1_ns)`.

- [ ] **Step 1: Write failing schema test for all 53 fields in exact order**

Assert field count and names match the approved schema exactly.

- [ ] **Step 2: Write failing metric tests**

Cases: successful actuation within Tmax; actuation after Tmax; no actuation; missing stimulus; out-of-order timestamps; valid I8; invalid I8.

- [ ] **Step 3: Run tests and verify failure**

Run: `python -m pytest host/tests/test_trial_schema.py host/tests/test_metrics.py -v`
Expected: FAIL because modules are missing.

- [ ] **Step 4: Implement `TrialRecord` validation**

Reject unknown exclusion codes and enforce `I4_physical_mitigation="NA"` when no physical feedback exists.

- [ ] **Step 5: Implement metric functions**

Return `None` for ineligible metrics; never impute a large latency for failed trials.

- [ ] **Step 6: Run tests**

Run: `python -m pytest host/tests/test_trial_schema.py host/tests/test_metrics.py -v`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add host/trial_schema.py host/metrics.py host/tests/test_trial_schema.py host/tests/test_metrics.py
git commit -m "feat: add frozen trial schema and metrics"
```

### Task 4: Audited CSV writer and orchestrator core

**Files:**
- Create: `host/logger.py`
- Create: `host/orchestrator.py`
- Test: `host/tests/test_logger.py`
- Test: `host/tests/test_orchestrator.py`

**Interfaces:**
- Consumes: `TrialRecord`, metric functions and protocol enums.
- Produces: `append_trial(path, record)`, `generate_counterbalanced_blocks(num_blocks, scenario, network_condition, seed)`, trial validity/exclusion flow.

- [ ] **Step 1: Write failing CSV round-trip test**

Assert one call writes exactly one header and one 53-field trial row; NA/None serialization is explicit and stable.

- [ ] **Step 2: Write failing counterbalance test**

With a fixed seed, assert every block contains one A1 and one A2 and that both AB and BA orders occur across a sufficiently sized schedule.

- [ ] **Step 3: Run tests and verify failure**

Run: `python -m pytest host/tests/test_logger.py host/tests/test_orchestrator.py -v`
Expected: FAIL because modules are missing.

- [ ] **Step 4: Implement logger and deterministic schedule generator**

Do not include physical-stimulus actuation code; the orchestrator only records externally supplied ground-truth trigger events.

- [ ] **Step 5: Add exclusion audit test**

A trial with a frozen exclusion code is written with `trial_valid=0`; an unexpected experimental result remains valid.

- [ ] **Step 6: Run all host tests**

Run: `python -m pytest host/tests -v`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add host/logger.py host/orchestrator.py host/tests
git commit -m "feat: add trial orchestrator and audited CSV logger"
```
