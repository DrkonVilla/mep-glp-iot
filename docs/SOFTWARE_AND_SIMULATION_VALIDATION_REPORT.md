# MEP GLP-IoT — Software and Simulation Validation Report
**Documento de Cierre de Fase Software / Simulación**
**Proyecto:** Arquitectura IoT edge-autónoma basada en MQTT y virtualización con Docker para detección y mitigación de fugas de GLP  
**Fecha de Validación:** 18 de octubre de 2026  
**Versión:** 1.0 (Congelada para Handoff a Fase Física)  

---

## 1. Software Architecture

La arquitectura software implementada desacopla las responsabilidades de detección, mitigación crítica y observabilidad en tres subsistemas independientes:

```
+-----------------------------------------------------------------------------------------+
|                                    NODO IOT EMBEBIDO                                    |
|                                                                                         |
|  +--------------------+       +-----------------------+       +----------------------+  |
|  | Sensores MQ-2/MQ-5 | ----> | Tarea ADC + Baseline  | ----> | Regla Local (A2)     |  |
|  | (10 Hz, 12-bit SAR)|       | Dinamico (SnO2 Counts)|       | delta_max >= 400     |  |
|  +--------------------+       +-----------------------+       +----------------------+  |
|                                                                          |              |
|                                                                          v              |
|  +--------------------+                                       +----------------------+  |
|  | Tarea Wi-Fi / MQTT | <------------------------------------ | Mitigacion Critica   |  |
|  | Telemetria (QoS 1) | (Observabilidad Desacoplada)          | GPIO26 -> HIGH       |  |
|  +--------------------+                                       +----------------------+  |
+-----------------------------------------------------------------------------------------+
                                           |
                                           v [1883/TCP]
+-----------------------------------------------------------------------------------------+
|                         INFRAESTRUCTURA DE RED VIRTUALIZADA                             |
|                                                                                         |
|  +-----------------------------------------------------------------------------------+  |
|  | Contenedor Proxy: mep_net_proxy (Alpine Linux + socat + Linux iproute2 tc netem)  |  |
|  | Control de Canal: B1 (Ideal) | B2 (tc netem delay/jitter/loss) | B3 (docker pause)|  |
|  +-----------------------------------------------------------------------------------+  |
+-----------------------------------------------------------------------------------------+
                                           |
                                           v [1884/TCP]
+-----------------------------------------------------------------------------------------+
|                              CLUSTER BROKER Y SERVICIO BACKEND                          |
|                                                                                         |
|  +-----------------------------------------+   +-------------------------------------+  |
|  | Broker MQTT: mep_emqx (EMQX v5.3.2)     | < | Decision Service:                   |  |
|  | Cluster saludable con persistencia     | - | mep_decision_service (Python 3.11)  |  |
|  +-----------------------------------------+   | Bucle Centralizado (A1)             |  |
|                                                +-------------------------------------+  |
+-----------------------------------------------------------------------------------------+
```

### Principios de Aislamiento
1. **Bucle Crítico A2:** Ejecutado en el microcontrolador bajo FreeRTOS sin dependencia sincrónica del socket de red. La falla del broker o del enlace no bloquea la evaluación del umbral ni el cambio del pin de mitigación.
2. **Bucle Centralizado A1:** Requiere la travesía completa: telemetría hacia el broker $\to$ decisión en el backend $\to$ comando de mitigación hacia el nodo. Su disponibilidad depende estrictamente de la salud del canal.
3. **Observabilidad vs. Control:** En A2, la telemetría MQTT cumple una función exclusiva de supervisión, auditoría y panel de control; no forma parte del circuito de disparo.
4. **Desacoplamiento Estricto del Gemelo Digital (`exposis_twin/`):**
   - El **núcleo científico experimental** utiliza la identidad de nodo `esp32-01` bajo el espacio de nombres estándar `glp/esp32-01/#` y produce el dataset del paper `experimental_results.csv`.
   - El **gemelo digital** (`exposis_twin/`) es un subsistema auxiliar para demostración didáctica tridimensional en la feria EXPOSIS 2026. En modo `SIMULATION` emplea exclusivamente el identificador reservado `demo-twin-01` y el espacio de nombres `glp/demo-twin-01/#`. En modo `LIVE` actúa como observador pasivo de `glp/esp32-01/#` sin intervenir en el control.
   - Sus artefactos de feria (interfaz 3D WebGL, WebSocket :8765 y playbook de stand) residen en su propio directorio `exposis_twin/` y no alteran la instrumentación ni los datos científicos del paper.

---

## 2. Docker Infrastructure Verification

La plataforma experimental MQTT se encuentra completamente virtualizada y desacoplada del hardware físico. La verificación operacional arrojó:

| Contenedor | Imagen | Estado | Puertos Mapeados | Salud / Función |
|:---|:---|:---|:---|:---|
| `mep_emqx` | `emqx/emqx:5.3.2` | Up (healthy) | `0.0.0.0:1884->1883/tcp`, `18083/tcp` | Broker MQTT principal |
| `mep_net_proxy` | `docker-network-impairment-proxy` | Up | `0.0.0.0:1883->1883/tcp` | Proxy `socat` con `NET_ADMIN` |
| `mep_decision_service` | `docker-decision-service` | Up | Red interna `glp_net` | Motor centralizado de decisión |

### Verificación de Puertos de Red
- **Puerto 1883 (Canal con Deterioro Proxy):** `TcpTestSucceeded : True`
- **Puerto 1884 (Canal Directo Broker EMQX):** `TcpTestSucceeded : True`

**Evidencias documentales archivadas:**
- [`evidence/01_infrastructure/docker_ps.txt`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/evidence/01_infrastructure/docker_ps.txt)
- [`evidence/01_infrastructure/network_ports.txt`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/evidence/01_infrastructure/network_ports.txt)
- [`evidence/01_infrastructure/docker_versions.txt`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/evidence/01_infrastructure/docker_versions.txt)

---

## 3. Experimental Data Schema & Clock Domain Contract

El esquema experimental congela **53 columnas maestras** ([`docs/EXPERIMENTAL_DATA_SCHEMA.md`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/docs/EXPERIMENTAL_DATA_SCHEMA.md)) con reglas estrictas de integridad metrológica.

### Delimitación de Dominios Temporales (Clock Domains)
Para evitar errores de correlación y deriva de reloj entre el host Windows/Linux y el microcontrolador:

1. **Dominio de Reloj Monotónico Embebido (`esp_timer_get_time()`, microsegundos $\mu s$):**
   - Utilizado para todas las magnitudes de reacción crítica:
     - $t_{\text{stimulus\_us}}$
     - $t_{\text{threshold\_us}}$
     - $t_{\text{decision\_us}}$
     - $t_{\text{actuation\_gpio\_us}}$
   - **Contrato en Arquitectura A1:** Cuando el comando centralizado arriba al ESP32 por MQTT, la marca de recepción $t_{\text{decision\_us}}$ se captura *en el microcontrolador*. De este modo, la latencia de decisión:
     $$I_1 = \frac{t_{\text{decision}} - t_{\text{threshold}}}{1000} \quad [\text{ms}]$$
     y el tiempo de respuesta:
     $$I_2 = \frac{t_{\text{actuation}} - t_{\text{stimulus}}}{1000} \quad [\text{ms}]$$
     se calculan **estrictamente dentro del mismo dominio de reloj del microcontrolador**, libres de sesgos por desalineación temporal entre computadores.

2. **Dominio de Reloj Monotónico del Host (`time.monotonic_ns()`, nanosegundos $ns$):**
   - Utilizado exclusivamente para orquestación y para la métrica de recuperación de enlace de red ($I_8$):
     $$I_8 = \frac{t_{1,\text{first\_valid\_telemetry}} - t_{0,\text{broker\_ready}}}{10^6} \quad [\text{ms}]$$
   - $t_0$ y $t_1$ se registran en el mismo reloj monotónico del host receptor.

### Regla de Mitigación Lógica vs. Física ($I_4$)
- `I4_gpio_mitigation` $\in \{0, 1\}$: Medible lógicamente mediante la conmutación a nivel ALTO del pin GPIO26 dentro de $T_{\max} = 1000$ ms.
- `I4_physical_mitigation` = `"NA"`: Permanece categorizado como no disponible hasta incorporar sensores independientes de flujo o corriente. **Se prohíbe transformar la salida lógica del pin en una afirmación de mitigación física del fluido.**

---

## 4. Trial Identification and Counterbalancing

Cada corrida experimental se identifica de forma inmutable mediante la sintaxis:
```regex
^(P\d{2}|EXP|SAT_S\d)_(A1|A2)_(B1|B2|B3)_R(\d{2})$
```

### Control de Sesgos por Bloques Pareados (Counterbalancing)
Para eliminar sesgos por deriva térmica de los semiconductores o fatiga de sensado:
- Los ensayos se agrupan en bloques pareados ($A_1$ y $A_2$ bajo la misma condición de red).
- El orden de presentación alterna estrictamente entre bloques (`A1_then_A2` vs. `A2_then_A1`).
- Se intercala un periodo obligatorio de venteo forzado ($t_{\text{washout}} \ge 120$ s).

**Cronogramas generados:**
- Prepiloto: [`config/trial_schedule_prepilot.csv`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/config/trial_schedule_prepilot.csv) (30 trials pareados).
- Experimento formal: [`config/trial_schedule_experiment.csv`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/config/trial_schedule_experiment.csv) (180 trials generados de forma provisional).

> [!NOTE]
> **Norma Metodológica de Tamaño Muestral:**
> *The formal experimental schedule was provisionally generated for 180 trials; the definitive sample size will be established after the pre-pilot using observed variance and statistical power analysis.*

---

## 5. Simulation Protocol

El protocolo de simulación reproduce la dinámica temporal y de comunicación sin emisión de gases:
1. **Configuración de Canal:** El script aplica la condición deseada mediante llamadas determinísticas a Docker (`tc netem` o `pause`).
2. **Registro de Estado:** Se captura el estado del demonio Docker y la disciplina `qdisc` en `docker_state.txt`.
3. **Inyección del Estímulo:** Generación de curva monotónica creciente de cuentas analógicas simulando la difusión de gas.
4. **Cruce de Umbral:** Registro monotónico en $t_{\text{threshold}}$ al superar $\Delta \ge 400$.
5. **Ejecución del Bucle Arquitectónico:**
   - En $A_1$: Travesía de red a través del proxy y espera del comando central.
   - En $A_2$: Evaluación local en microsegundos y despacho de mitigación desacoplada.
6. **Captura y Generación de Evidencias:** Escritura de `trial.csv`, `events.jsonl` y `screenshot.png`.

---

## 6. Six-Condition Matrix ($2 \times 3$)

| Celda | Arquitectura | Canal de Red | Mecanismo de Inyección de Red |
|:---|:---|:---|:---|
| **$A_1B_1$** | Centralizada ($A_1$) | Normal ($B_1$) | Proxy activo sin retardo artificial (`qdisc del dev eth0 root`) |
| **$A_1B_2$** | Centralizada ($A_1$) | Degradada ($B_2$) | `tc netem delay 200ms 50ms distribution normal loss 10%` |
| **$A_1B_3$** | Centralizada ($A_1$) | Interrumpida ($B_3$) | `docker pause mep_net_proxy` (ruta MQTT no disponible) |
| **$A_2B_1$** | Edge-autónoma ($A_2$) | Normal ($B_1$) | Proxy activo sin retardo artificial |
| **$A_2B_2$** | Edge-autónoma ($A_2$) | Degradada ($B_2$) | `tc netem delay 200ms 50ms distribution normal loss 10%` |
| **$A_2B_3$** | Edge-autónoma ($A_2$) | Interrumpida ($B_3$) | `docker pause mep_net_proxy` (ruta MQTT no disponible) |

---

## 7. Functional Simulation Results

Los resultados cuantitativos obtenidos de la corrida completa de la matriz de simulación se resumen a continuación:

### Table 5: Functional simulation results across the $2 \times 3$ experimental matrix

| Condition | $I_1$ Decision latency | $I_2$ Response time | $I_3$ Continuity | $I_4^{\text{log}}$ Logical Mitigation |
|:---:|:---:|:---:|:---:|:---:|
| **$A_1B_1$** | 18.40 ms | 71.60 ms | 1 | 1 |
| **$A_1B_2$** | 224.50 ms | 277.70 ms | 1 | 1 |
| **$A_1B_3$** | N/A -- timeout | N/A -- timeout | 0 | 0 |
| **$A_2B_1$** | 0.85 ms | 54.05 ms | 1 | 1 |
| **$A_2B_2$** | 0.85 ms | 54.05 ms | 1 | 1 |
| **$A_2B_3$** | 0.85 ms | 54.05 ms | 1 | 1 |

*Nota de rigor:* Dado que cada celda de simulación se ejecutó como una demostración funcional unitaria ($N=1$), los resultados de continuidad se reportan como evento observado ($I_3=1$) o interrumpido ($I_3=0$), reservando las métricas porcentuales para las series experimentales con réplicas.

### Interpretación Científica Rigurosa
> *"Under the implemented simulation model, the centralized architecture showed an increase in decision latency from 18.40 ms under $B_1$ to 224.50 ms under the provisional $B_2$ impairment. Under $B_3$, the centralized control loop could not be completed. In contrast, the local critical decision path implemented for $A_2$ remained available under the three simulated network conditions, with a recorded decision latency of 0.85 ms in the current deterministic simulation configuration.*
>
> *These observations validate the expected functional behavior of the implemented architectures and the experimental instrumentation. They do not constitute evidence of physical LPG detection performance or statistical superiority of $A_2$."*

---

## 8. Automated Logging Pipeline

Se dispone de dos herramientas de captura completamente operativas:
1. [`scripts/run_simulation_matrix.py`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/scripts/run_simulation_matrix.py): Automatiza la corrida de la matriz completa, la conmutación de red y el archivo de artefactos.
2. [`scripts/log_trial.py`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/scripts/log_trial.py): Receptor en tiempo real para puerto serial/UART (`COM5` o configurable) y para modo reproducción (*file replay*). Integra [`TrialHarness`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/integration/harness.py) para validar la sintaxis JSON, verificar que no existan tramas espurias y persistir automáticamente la fila en `experimental_results.csv`.

---

## 9. Statistical Pipeline

El script [`scripts/analyze_results.py`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/scripts/analyze_results.py) implementa el flujo de análisis inferencial completo:
- **Test de Normalidad:** Shapiro-Wilk sobre $I_1$ y $I_2$.
- **Selección de Prueba Continua:** Test $t$ de Student pareado si la distribución es normal ($p \ge 0.05$) o prueba de rangos con signo de Wilcoxon si es no normal ($p < 0.05$).
- **Variables Binarias:** Prueba exacta de McNemar sobre pares discordantes de continuidad operacional ($I_3$) y mitigación ($I_4$) bajo la condición de falla $B_3$.
- **Control de Error Tipo I:** Ajuste de Holm-Bonferroni sobre la familia de hipótesis pareadas.
- **Manejo de Muestra:** Detecta automáticamente muestras unitarias ($N=1$) e imprime advertencias de "Muestra insuficiente" sin fabricar p-valores espurios.

---

## 10. Test-Suite Verification & Software Quality

La suite de pruebas del proyecto fue ejecutada en su totalidad con `pytest`:

```
======================= 148 passed, 1 skipped in 13.01s =======================
```

### Distribución de Pruebas Verificadas
- Contratos de Docker y Smoke tests: 8 passed
- Gateway, WebSockets, Adaptador MQTT y Simulador: 38 passed
- Contratos estáticos y de arquitectura de Firmware: 15 passed
- Servicio de decisión, métricas y control de red en Host: 53 passed
- Harness de integración, sondas de red y escenarios: 26 passed
- Auditoría de preparación prepiloto: 8 passed
- Pruebas físicas en vivo (`test_hardware_live.py`): 1 skipped (requiere ESP32 físico con `MEP_HARDWARE=1`)

> [!IMPORTANT]
> **Distinción Metodológica:**
> *Los 148 tests aprobados no validan la hipótesis científica de superioridad ni el comportamiento físico frente al gas; constituyen evidencia formal de verificación del software, reproducibilidad de la plataforma experimental e integridad de los contratos de comunicación.*

---

## 11. Known Limitations (Fase Software)

1. **Sin Caracterización Térmica Real:** La simulación asume un baseline instantáneo y estable; los sensores MQ físicos requerirán un tiempo de warm-up y presentarán deriva térmica real.
2. **Parámetros $B_2$ Demostrativos:** Los valores de retardo (200 ms), jitter (50 ms) y pérdida (10%) son preliminares y deben ser calibrados tras el prepiloto para garantizar $B_1 < B_2 < B_3$.
3. **Ausencia de Sensor Físico de Mitigación:** La señal $I_4$ es puramente lógica (GPIO26 en ALTO). No mide caudal de aire, velocidad de giro del ventilador ni corriente del motor.
4. **Reloj de Simulación Monotónico Sintético:** La latencia $I_1 = 0.85$ ms en A2 representa la evaluación computacional pura del microcontrolador sin considerar jitter por colas de FreeRTOS con carga Wi-Fi saturada.

---

## 12. Handoff Requirements for Physical Phase

Para transferir el sistema a la fase con hardware físico, se requiere ejecutar la siguiente secuencia rigurosa:

```
FASE 1 — Arquitectura                           ✅ COMPLETA
FASE 2 — Infraestructura Docker                 ✅ COMPLETA
FASE 3 — Simulación factorial 2×3               ✅ COMPLETA
FASE 4 — Instrumentación y esquema de datos     ✅ COMPLETA
FASE 5 — Automatización estadística             ✅ PREPARADA
FASE 6 — Artefactos preliminares del paper      ✅ PREPARADOS
-------------------------------------------------------------------------
FASE 7 — Integración física                     🟡 RETOMAR AL RECIBIR HARDWARE
FASE 8 — Caracterización MQ                     ⏳ PENDIENTE
FASE 9 — Prepiloto físico                       ⏳ PENDIENTE
FASE 10 — Tamaño muestral definitivo            ⏳ DEPENDE DEL PREPILOTO
FASE 11 — Experimento físico 2×3                ⏳ PENDIENTE
FASE 12 — Inferencia estadística final          ⏳ PENDIENTE
```

### Requisitos Inmediatos al Conectar el ESP32:
1. Conectar a puerto USB y verificar puerto COM disponible (`[System.IO.Ports.SerialPort]::GetPortNames()`).
2. Configurar credenciales privadas en [`firmware/include/mep_config_local.h`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/firmware/include/mep_config_local.h) (sin comitear).
3. Compilar y flashear firmware de producción:
   `pio run -d firmware -e esp32dev -t upload --upload-port COM5`
4. Completar el checklist de aceptación 9/9 en [`docs/EXPERIMENTAL_CHECKLIST.md`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/docs/EXPERIMENTAL_CHECKLIST.md).
5. Iniciar la sesión de caracterización de warm-up y baseline según [`docs/PREPILOT_PROTOCOL.md`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/docs/PREPILOT_PROTOCOL.md).
6. Ejecutar los ensayos del prepiloto bajo estímulo físico controlado en laboratorio y registrar los datos con [`scripts/log_trial.py`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/scripts/log_trial.py).
