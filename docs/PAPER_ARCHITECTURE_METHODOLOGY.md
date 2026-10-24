# MEP GLP-IoT — Arquitectura y Metodología para el Paper
**Documento de Redacción Académica — Entregable 17**
**Proyecto:** Arquitectura IoT edge-autónoma basada en MQTT y virtualización con Docker para detección y mitigación de fugas de GLP  

---

## 1. Evolución del Artículo

El artículo evoluciona de su versión preliminar hacia la estructura definitiva basada en evidencia empírica:

```
Versión Inicial:
VI. Simulation and Preliminary Results
        ↓
Versión Definitiva:
VI. Experimental Results
    A. Sensor and Baseline Characterization
    B. Pre-pilot Validation
    C. Decision Latency (I1)
    D. Total Response Time (I2)
    E. Operational Continuity (I3)
    F. Logical Mitigation vs. Physical Feedback (I4)
    G. Fault Handling and Safety Enforcement (I5, I6, I7)
    H. Network Outage Recovery (I8)
    I. Comparative Analysis: Centralized (A1) vs. Edge-Autonomous (A2)
VII. Discussion
```

---

## 2. Texto Académico Producido (Sección IV: System Architecture)

### IV. SYSTEM ARCHITECTURE

The proposed architecture addresses the critical vulnerability of centralized IoT safety systems, wherein actuator control depends upon continuous cloud/broker reachability. The platform is decoupled into three primary tiers:

#### A. Edge Sensing and Autonomous Actuation Subsystem
The edge device comprises an Espressif ESP32 dual-core microcontroller (240 MHz, Xtensa LX6) interfaced with dual metal-oxide semiconductor (MOS) gas sensors: an MQ-2 sensor characterized for LPG, propane, and butane, and an MQ-5 sensor characterized for LPG and natural gas. The analog sensor signals are conditioned via resistive voltage dividers to match the 3.3 V dynamic range of the internal 12-bit successive-approximation register (SAR) ADC.

Under the edge-autonomous paradigm ($A_2$), the microcontroller executes a high-priority FreeRTOS task that samples the analog channels at 10 Hz, computes dynamic differential baselines, evaluates the safety threshold rule ($\Delta_{\max} \ge 400$ counts), and triggers the digital mitigation output (GPIO26 switched HIGH) directly within the local hardware clock domain. Concurrently, an asynchronous network task formats JSON telemetry payloads and publishes them via MQTT QoS 1 to the broker for cloud logging and dashboard observability. Under the centralized paradigm ($A_1$), the local decision rule is deactivated: the edge node publishes raw delta telemetry and awaits a remote command payload (`{"command": "SET_STATE", "target_state": "ALERT"}`) before asserting the mitigation output.

#### B. Virtualized Network Impairment Layer
To evaluate system resilience under realistic, repeatable communication degradations without physical cable tampering, an intermediate proxy container (`mep_net_proxy`) based on Alpine Linux is interposed between the IoT edge node and the message broker. The proxy leverages Linux `iproute2` and `tc netem` (traffic control network emulator) on its egress network interface, enabling deterministic injection of packet delay, jitter, and loss:
- **Condition $B_1$ (Ideal):** Direct TCP stream forwarding via `socat` with unmodified queuing discipline.
- **Condition $B_2$ (Degraded):** `netem delay 200ms 50ms distribution normal loss 10%`.
- **Condition $B_3$ (Interrupted):** Controlled execution of `docker pause mep_net_proxy`, halting socket forwarders without tearing down the internal broker process, thereby emulating path disruption between the field edge node and MQTT infrastructure.

#### C. Centralized Decision Service and Broker Cluster
The backend infrastructure utilizes an EMQX 5.3.2 enterprise MQTT broker, listening on ports 1883 (proxied) and 1884 (direct), alongside an autonomous Python decision microservice. In architecture $A_1$, this microservice ingests `mep/+/telemetry`, evaluates the identical risk rule, and dispatches mitigation commands to `mep/+/command`.

---

## 3. Texto Académico Producido (Sección V: Experimental Methodology)

### V. EXPERIMENTAL METHODOLOGY

#### A. Factorial Treatment Structure ($2 \times 3$)
The primary experiment follows a full factorial design with two controlled factors:
1. **Architecture Mode ($A$):** $A_1$ (Centralized MQTT Loop) vs. $A_2$ (Edge-Autonomous Loop).
2. **Network Condition ($B$):** $B_1$ (Normal), $B_2$ (Degraded: delay/jitter/loss), and $B_3$ (Interrupted communication path).

#### B. Counterbalanced Block Randomization
To control for progressive sensor heating, temporal ambient drift, and potential residual gas saturation between successive trials, treatments are administered in **counterbalanced paired blocks**. Each block pairs an $A_1$ trial and an $A_2$ trial under an identical network condition ($B_k$). Presentation order within blocks alternates systematically ($A_1$-then-$A_2$ vs. $A_2$-then-$A_1$), with a mandatory forced-ventilation washout period of at least $t_{\text{washout}} \ge 120$ s between injections.

#### C. Unified Clock Domain and Timestamp Integrity
To eliminate clock skew and network synchronization errors between the Linux host and the embedded node, all time-critical latency metrics ($I_1, I_2$) are captured strictly using the ESP32 hardware monotonic timer (`esp_timer_get_time()`, 1 $\mu$s resolution):
- **$t_{\text{stimulus}}$:** Instant of gas pulse injection, detected either by optical barrier or rising-edge electrical sync.
- **$t_{\text{threshold}}$:** Instant at which $\max(\Delta_{MQ-2}, \Delta_{MQ-5}) \ge 400$ counts.
- **$t_{\text{decision}}$:** Instant when the alert decision is committed (locally in $A_2$ or upon parsing the received MQTT command packet in $A_1$).
- **$t_{\text{actuation}}$:** Instant when GPIO26 transitions from LOW to HIGH.

Decision latency is defined as $I_1 = (t_{\text{decision}} - t_{\text{threshold}})$, and total response time as $I_2 = (t_{\text{actuation}} - t_{\text{stimulus}})$.

#### D. Integrity Rule: Logical vs. Physical Mitigation
In compliance with strict measurement integrity standards, the study defines:
- **$I_4^{\text{logical}}$:** Observable digital state transition of the MCU output pin within $T_{\max} = 1000$ ms.
- **$I_4^{\text{physical}}$:** Real operational airflow or motor current drawn by an extraction fan.  
*Because the current stage does not incorporate an independent physical tachometer or current sensor, all reported mitigation values in this paper strictly represent logical mitigation ($I_4^{\text{logical}}$), and physical mitigation is documented as NA.*

#### E. Statistical Hypothesis Testing Strategy
Prior to parametric testing, distributional normality of continuous metrics ($I_1, I_2$) is tested via the Shapiro-Wilk test ($\alpha = 0.05$). Paired continuous comparisons across architectures within the same network block ($A_1 \text{ vs. } A_2 \mid B_k$) are conducted using a paired Student's $t$-test (if normal) or the Wilcoxon signed-rank test (if non-normal). Binary endpoints ($I_3$ operational continuity and $I_4$ mitigation success) under network failure ($B_3$) are evaluated via McNemar's exact test for paired nominal data. Family-wise error rate across multiple comparisons is controlled via the Holm-Bonferroni step-down adjustment.

#### F. Sample Size Policy
The formal experimental schedule was provisionally generated for 180 trials; the definitive sample size will be established after the pre-pilot using observed variance and formal statistical power analysis.

---

## 4. Texto Académico Producido (Sección VI: Simulation and Preliminary Results)

### VI. SIMULATION AND PRELIMINARY RESULTS

#### A. Simulation Environment and Matrix Execution
The simulation environment is intended to validate the experimental workflow, state machines, and logging pipeline before conducting trials with controlled physical stimuli under an appropriate laboratory safety protocol. The complete $2 \times 3$ matrix was executed against the real Docker containerized infrastructure, including the EMQX broker, network impairment proxy (`tc netem`), and decision service.

Table 5 presents the quantitative observations obtained across the six simulated conditions.

#### Table 5: Functional simulation results across the $2 \times 3$ experimental matrix

| Condition | $I_1$ Decision latency | $I_2$ Response time | $I_3$ Continuity | $I_4^{\text{log}}$ Logical Mitigation |
|:---:|:---:|:---:|:---:|:---:|
| $A_1B_1$ | 18.40 ms | 71.60 ms | 1 | 1 |
| $A_1B_2$ | 224.50 ms | 277.70 ms | 1 | 1 |
| $A_1B_3$ | N/A -- timeout | N/A -- timeout | 0 | 0 |
| $A_2B_1$ | 0.85 ms | 54.05 ms | 1 | 1 |
| $A_2B_2$ | 0.85 ms | 54.05 ms | 1 | 1 |
| $A_2B_3$ | 0.85 ms | 54.05 ms | 1 | 1 |

*Note: In this single-trial demonstration per cell ($N = 1$), operational continuity is reported as an observed event ($I_3 = 1$) or interruption ($I_3 = 0$), reserving percentage metrics for replicate series.*

#### B. Architectural Interpretation
Under the implemented simulation model, the centralized architecture showed an increase in decision latency from 18.40 ms under $B_1$ to 224.50 ms under the provisional $B_2$ impairment (see Figure 7). Under $B_3$, the centralized control loop could not be completed, demonstrating that remote mitigation fails when the communication proxy path is paused.

In contrast, the local critical decision path of $A_2$ remained operational under the simulated network impairment across all three network conditions (see Figure 9), with a recorded decision latency of 0.85 ms in the current deterministic simulation configuration.

> **Methodological Boundary:**  
> These observations validate the expected functional behavior of the implemented architectures and the experimental instrumentation. They do not constitute evidence of physical LPG detection performance or statistical superiority of $A_2$.

The 148 passed automated tests in the test suite confirm the software verification and platform reproducibility of the experimental system, establishing a reliable baseline for the subsequent physical pre-pilot phase.
