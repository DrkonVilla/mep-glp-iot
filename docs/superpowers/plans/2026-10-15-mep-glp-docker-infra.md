# MEP GLP Docker Infrastructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Provide a reproducible Docker Desktop stack with EMQX, A1 decision service and a single MQTT impairment proxy through which the physical ESP32 traffic enters.

**Architecture:** EMQX stays on an internal Docker network. The ESP32 connects to host port 1883 mapped only to the impairment proxy; the proxy forwards to EMQX and owns NET_ADMIN so `tc netem` can alter the forwarded path. Host/orchestrator uses direct EMQX port 1884 only for control/observation that must not be impaired.

**Tech Stack:** Docker Desktop/Compose, WSL2 backend, EMQX Community 5.x, Alpine Linux, iproute2, socat, Python 3.11 decision-service image.

**Spec:** `docs/superpowers/specs/2026-10-15-mep-glp-prepiloto-design.md`

## Global Constraints

- Host port 1883 is reserved for physical ESP32 → impairment proxy.
- Host port 1884 maps directly to EMQX MQTT for host-side observation/control.
- Host port 18083 maps to EMQX dashboard.
- Proxy must have `NET_ADMIN`; EMQX must not be directly exposed on host 1883.
- B2 values remain configurable and provisional until measured.
- B3 for the physical path is implemented by pausing/stopping the proxy; broker-stop scenario remains a separate explicit integration case.

## Review Focus

1. ESP32 could accidentally bypass the proxy via 1884; config/tests must make physical endpoint unambiguous.
2. `tc` may apply to the wrong interface/direction; verification must observe actual RTT/delivery change.
3. Proxy restart may erase qdisc state; control script must always reapply/verify condition.
4. Container health may report ready before MQTT is usable; readiness checks must connect/publish, not only inspect process state.
5. Pausing the proxy must not pause host direct-control access to EMQX.

---

### Task 1: Compose stack and network boundaries

**Files:**
- Create: `docker/docker-compose.yml`
- Create: `docker/proxy/Dockerfile`
- Create: `docker/decision/Dockerfile`
- Create: `docker/.env.example`
- Test: `docker/tests/test_compose_static.py`

**Interfaces:**
- Consumes: `host/decision_service.py` from host-core plan.
- Produces: services `mep_emqx`, `mep_net_proxy`, `mep_decision_service` on network `glp_net`.

- [ ] **Step 1: Write failing static compose tests**

Assert ports `1883→proxy`, `1884→emqx:1883`, `18083→emqx:18083`, proxy NET_ADMIN capability, and decision service internal broker host `emqx`.

- [ ] **Step 2: Run test and verify failure**

Run: `python -m pytest docker/tests/test_compose_static.py -v`
Expected: FAIL because compose files are absent.

- [ ] **Step 3: Implement Dockerfiles and compose**

Build proxy image with `iproute2` + `socat` at image-build time rather than installing packages every container start.

- [ ] **Step 4: Run static tests**

Run: `python -m pytest docker/tests/test_compose_static.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add docker
git commit -m "feat: add EMQX impairment proxy stack"
```

### Task 2: Network-condition controller

**Files:**
- Create: `host/network_control.py`
- Test: `host/tests/test_network_control.py`

**Interfaces:**
- Produces: `set_b1_normal()`, `set_b2_degraded(delay_ms, jitter_ms, loss_pct)`, `set_b3_offline()`, `restore_proxy()`, `inspect_qdisc()`.

- [ ] **Step 1: Write failing command-construction tests**

Mock subprocess and assert exact docker/tc commands, interface discovery behavior and idempotent B1 cleanup.

- [ ] **Step 2: Run tests and verify failure**

Run: `python -m pytest host/tests/test_network_control.py -v`
Expected: FAIL because module is missing.

- [ ] **Step 3: Implement controller with explicit error handling**

Do not hard-code `eth0` without inspection; resolve the proxy's default egress interface first and log the applied qdisc.

- [ ] **Step 4: Add invalid-parameter tests**

Reject negative delay/jitter, loss outside 0..100, and missing proxy container.

- [ ] **Step 5: Run tests**

Run: `python -m pytest host/tests/test_network_control.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add host/network_control.py host/tests/test_network_control.py
git commit -m "feat: add deterministic network condition controller"
```

### Task 3: Docker smoke checks

**Files:**
- Create: `docker/scripts/smoke_test.py`
- Create: `docker/README.md`

**Interfaces:**
- Produces: non-destructive connectivity check for direct EMQX path and proxied MQTT path.

- [ ] **Step 1: Implement smoke check**

It must connect to host ports 1884 and 1883, publish/subscribe a test topic, and exit nonzero on failure.

- [ ] **Step 2: Start stack and run smoke test**

Run: `docker compose -f docker/docker-compose.yml up -d --build`
Then: `python docker/scripts/smoke_test.py`
Expected: both paths report MQTT round-trip success.

- [ ] **Step 3: Apply B3 and re-run path-specific smoke checks**

Expected: proxied 1883 path fails while direct 1884 control path remains reachable.

- [ ] **Step 4: Restore B1 and verify both paths recover**

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add docker/scripts/smoke_test.py docker/README.md
git commit -m "test: add docker MQTT smoke verification"
```
