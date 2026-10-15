# MEP GLP Integration and Pilot-Readiness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove the combined MEP satisfies the pre-pilot exit criteria without yet running hazardous or definitive physical gas trials.

**Architecture:** Integration tests exercise A1/A2 messaging, network conditions B1/B2/B3, recovery S5, fault injection S6 and unsafe-command S7 using synthetic/safe inputs. Physical timing fields are validated with externally generated STIMULUS_SYNC events; no automated GLP release is part of this plan.

**Tech Stack:** pytest, paho-mqtt, pyserial, Docker Compose, `tc netem`, PlatformIO serial monitor/tools.

**Spec:** `docs/superpowers/specs/2026-10-15-mep-glp-prepiloto-design.md`

## Global Constraints

- Integration dry-runs may inject synthetic sensor values or safe bench signals; definitive physical GLP trials are out of scope.
- B2 must be validated by observed RTT/delivery behavior through the proxy, not just qdisc configuration.
- A1/A2 paired comparisons must use identical synthetic event vectors.
- If observed B2 does not match the configured condition within the pre-pilot verification tolerance, mark `ERR_05_NETEM_MISMATCH`; the tolerance itself is recorded as provisional and not used as a scientific endpoint.
- I2 is only computed when valid STIMULUS_SYNC and actuation timestamps exist in the same ESP32 clock domain.

## Review Focus

1. Direct EMQX host path must not accidentally be used by ESP32 during B2/B3 tests.
2. B3 failure must leave A2 local loop functioning while A1 cannot receive a central decision.
3. Recovery timing I8 must use host monotonic timestamps only.
4. Synthetic fault injection must be clearly labeled and never mixed with physical trials.
5. CSV row must be complete/auditable even when a metric is NA or the trial is invalid.

---

### Task 1: Host-side MQTT/serial integration harness

**Files:**
- Create: `integration/harness.py`
- Create: `integration/tests/test_harness_unit.py`

**Interfaces:**
- Consumes: host orchestrator/logger, network controller and firmware event schema.
- Produces: start/end dry-run trial, parse serial JSON, await MQTT ack/telemetry, build `TrialRecord`.

- [ ] **Step 1: Write failing parser/state tests using recorded JSON fixtures**

Include valid summary, malformed JSON, duplicate event, missing timestamp and reset fault.

- [ ] **Step 2: Implement harness parser/state machine**

A malformed event cannot silently complete a trial.

- [ ] **Step 3: Run tests**

Run: `python -m pytest integration/tests/test_harness_unit.py -v`
Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add integration
git commit -m "feat: add MEP integration harness"
```

### Task 2: RTT/delivery preflight for B2 verification

**Files:**
- Create: `integration/network_probe.py`
- Create: `integration/tests/test_network_probe.py`

**Interfaces:**
- Produces: `ProbeResult(rtt_ms, sent, received, loss_pct)` and `verify_condition(configured, observed) -> bool`.

- [ ] **Step 1: Write failing probe-accounting tests**

Assert sequence matching, timeout accounting, duplicate ACK handling and loss calculation.

- [ ] **Step 2: Implement lightweight MQTT PING/ACK probe**

Use dedicated preflight topics so probe traffic does not contaminate I1/I2 trial timing.

- [ ] **Step 3: Add mismatch test**

If observed impairment is absent, the harness must assign `ERR_05_NETEM_MISMATCH` before a trial starts.

- [ ] **Step 4: Run tests**

Run: `python -m pytest integration/tests/test_network_probe.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add integration/network_probe.py integration/tests/test_network_probe.py
git commit -m "feat: add network impairment preflight probe"
```

### Task 3: A1/A2 end-to-end dry-run scenarios

**Files:**
- Create: `integration/scenarios.py`
- Create: `integration/tests/test_scenarios.py`

**Interfaces:**
- Produces scenario runners for B1, B2, B3, S5, S6a/S6b and S7 using synthetic/safe events.

- [ ] **Step 1: Add B1 A1/A2 parity dry-run**

Expected: identical predicted risk for identical deltas; A1 decision traverses MQTT while A2 decision is local.

- [ ] **Step 2: Add B3 outage dry-run**

Expected: A2 still raises ALERT/logical mitigation from synthetic threshold crossing; A1 produces no central actuation command while proxy is offline; firmware remains responsive.

- [ ] **Step 3: Add S5 recovery dry-run**

Expected: I8 is measured exclusively from host `monotonic_ns` and local A2 state is unchanged by reconnection.

- [ ] **Step 4: Add S6/S7 dry-runs**

Expected: malformed payload/sensor-stuck events are isolated; unsafe mitigation-off command is rejected during ALERT.

- [ ] **Step 5: Run integration suite with Docker stack and connected ESP32**

Run: `python -m pytest integration/tests -v -m hardware`
Expected: PASS for available hardware-dependent tests; unavailable fan feedback remains NA, not failure.

- [ ] **Step 6: Commit**

```bash
git add integration
git commit -m "test: add end to end prepilot scenarios"
```

### Task 4: Pilot-readiness audit

**Files:**
- Create: `scripts/prepilot_audit.py`
- Create: `docs/PREPILOT_READINESS.md`

**Interfaces:**
- Produces a machine-readable/pass-fail audit for the eight exit criteria in the spec.

- [ ] **Step 1: Implement audit checks**

Check: A1/A2 rule parity; EMQX telemetry/status/command/ack; automatic CSV row; reproducible B1/B3; observed B2; same-clock I1/I2 eligibility; logical-vs-physical I4 distinction; no ppm fields.

- [ ] **Step 2: Run full host/unit/integration verification**

Run: `python -m pytest host/tests docker/tests integration/tests -v`
Expected: PASS (hardware-marked tests may require connected ESP32 and are run separately).

- [ ] **Step 3: Build firmware**

Run: `pio test -d firmware -e native && pio run -d firmware -e esp32dev`
Expected: PASS/SUCCESS.

- [ ] **Step 4: Generate readiness report**

Run: `python scripts/prepilot_audit.py`
Expected: report clearly distinguishes PASS, BLOCKED_BY_HARDWARE and FAIL; missing fan feedback may be BLOCKED_BY_HARDWARE but does not block logical MEP dry-runs.

- [ ] **Step 5: Commit**

```bash
git add scripts/prepilot_audit.py docs/PREPILOT_READINESS.md
git commit -m "chore: add prepilot readiness audit"
```
