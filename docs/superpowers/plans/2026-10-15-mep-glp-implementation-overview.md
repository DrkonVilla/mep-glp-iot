# MEP GLP IoT Implementation Plan — Overview

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the pre-pilot Minimum Experimental Product (MEP) that can compare centralized broker-mediated decision making (A1) against edge-autonomous decision making (A2) on the same ESP32 prototype and generate auditable trial-level data.

**Architecture:** The MEP is split into four coupled but independently testable subsystems: host-side experimental core, Docker/EMQX network infrastructure, ESP32 firmware, and end-to-end integration. The ESP32 always owns physical timing for I1/I2; the host orchestrator owns I8 timing. A1 and A2 use identical rules, thresholds, topics/QoS, hardware and trial stimuli; only the location of the critical decision changes.

**Tech Stack:** Windows 11, Docker Desktop + WSL2, EMQX Community 5.x, Python 3.11, paho-mqtt 2.1.0, pytest, ESP32-WROOM-32, Arduino framework/PlatformIO, ArduinoJson, PubSubClient, FreeRTOS, `esp_timer_get_time()`.

**Spec:** `docs/superpowers/specs/2026-10-15-mep-glp-prepiloto-design.md`

## Global Constraints

- Hardware pins remain: MQ-2 GPIO34, MQ-5 GPIO35, green LED GPIO25, red LED GPIO23, active buzzer GPIO19, STIMULUS_SYNC GPIO27, future MITIGATION_FAN GPIO26, future ACTUATOR_FB GPIO32.
- Provisional pre-pilot thresholds remain `WARNING >= 150` and `ALERT >= 400` on `max(delta_mq2, delta_mq5)`; no ppm claims.
- A1 and A2 must share the exact same deterministic risk rule and output policy.
- MQTT telemetry uses QoS 0; alert/command/ack use QoS 1; status is retained with LWT.
- MQTT must not block the A2 critical control loop.
- I1/I2 timestamps use only the ESP32 monotonic clock; I8 uses only the host/orchestrator monotonic clock.
- One CSV row represents one experimental trial, never one ADC sample.
- Until a real fan/actuator is installed, `I4_gpio_mitigation` is measurable and `I4_physical_mitigation` must be `NA`.
- Physical trials must use a safe, externally controlled stimulus under the laboratory safety protocol; implementation must not automate or prescribe hazardous GLP release.
- Unexpected outcomes are never exclusion criteria; only the six frozen exclusion codes may invalidate a trial.
- B2 parameters are provisional until verified on real ESP32↔proxy traffic during the pilot.

## Review Focus

1. **A1/A2 rule drift:** backend and firmware could silently diverge; tests must share fixed rule vectors and reject mismatches.
2. **Stale/malformed MQTT data:** missing fields, duplicate sequence IDs or malformed JSON must not cause actuation or corrupt a trial.
3. **Broker/proxy outage:** A2 must keep its local loop responsive while reconnect attempts occur off the critical path; A1 must fail gracefully without blocking firmware.
4. **Invalid timing:** negative/out-of-order timestamps or missing STIMULUS_SYNC must mark the relevant metric `NA` and make the trial ineligible for I2 rather than inventing a value.
5. **Network-shaping mismatch:** configured impairment is not enough; the integration task must verify observed RTT/delivery behavior and mark `ERR_05_NETEM_MISMATCH` if it is not achieved.

---

## Plan Decomposition

Implementation is intentionally split into four plans so each subsystem can be reviewed and tested independently:

1. `2026-10-15-mep-glp-host-core.md` — shared rule package, central A1 decision service, trial schema, logger/orchestrator and host-side tests.
2. `2026-10-15-mep-glp-docker-infra.md` — EMQX, impairment proxy and deterministic B1/B2/B3 controls.
3. `2026-10-15-mep-glp-firmware.md` — ESP32 state machine, A1/A2 modes, non-blocking communications and structured serial/MQTT events.
4. `2026-10-15-mep-glp-integration.md` — end-to-end verification, RTT probe, scenario checks and pre-pilot readiness gate.

## Execution Order

Host core → Docker infrastructure → Firmware → Integration.

Each component must pass its own tests before the next component is integrated. No physical pilot is executed by these plans; the output is a pilot-ready MEP and dry-run evidence.
