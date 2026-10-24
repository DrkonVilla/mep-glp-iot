# Playbook Oficial del Asistente Técnico — EXPOSIS 2026
## Proyecto IoT: Arquitectura Edge-Autónoma para Mitigación de Fugas de GLP
**Ingeniería de Sistemas — Universidad Nacional de Trujillo (Periodo 2026-II)**  
**Docente:** Ing. José Gómez Avila

---

## 1. Identidad y Propósito del Proyecto

* **Título:** Arquitectura IoT edge-autónoma basada en MQTT y virtualización con Docker para detección y mitigación de fugas de GLP.
* **Contexto de aplicación:** Entornos gastronómicos comerciales y restaurantes con múltiples puntos de cocción y fuentes descentralizadas de GLP.
* **Premisa fundamental:** **«La seguridad crítica no debería depender exclusivamente de la disponibilidad de la red».**
* **Naturaleza del trabajo:** No es una simple alarma doméstica ni un producto comercial cerrado; es una **plataforma experimental rigurosa y reproducible** para evaluar cómo se comportan diferentes arquitecturas ante la degradación o colapso de la conectividad.

---

## 2. Comparativa de Arquitecturas

| Dimensión | A1 — Centralizada (Mediada por Broker) | A2 — Edge-Autónoma (Propuesta) |
|---|---|---|
| **Ruta de decisión** | Sensor $\rightarrow$ ESP32 $\rightarrow$ Red/Proxy $\rightarrow$ Broker EMQX $\rightarrow$ Servicio de Decisión $\rightarrow$ Broker $\rightarrow$ ESP32 $\rightarrow$ Actuación | Sensor $\rightarrow$ ESP32 $\rightarrow$ Decisión Local $\rightarrow$ Actuación Local |
| **Rol de MQTT** | Transporte sincrónico esencial en el bucle cerrado de control y actuación. | Canal asíncrono para telemetría, supervisión, configuración y auditoría. |
| **Comportamiento en caída de red ($B_3$)** | El bucle se rompe; el actuador no recibe la orden de mitigación. | Continúa operando localmente; mitiga en microsegundos sin red. |
| **Estado actual de validación** | Plataforma e instrumentación implementadas; validación estadística formal pendiente. | Plataforma e instrumentación implementadas; validación estadística formal pendiente. |

> [!IMPORTANT]
> **Regla de oro:** Nunca afirmar que *"ya se demostró estadísticamente que A2 es superior"*. La formulación correcta es:  
> *«Estamos implementando y validando la plataforma experimental que permitirá cuantificar y contrastar formalmente ambas arquitecturas»*.

---

## 3. Hardware y Acondicionamiento de Señal

### 3.1 Mapeo de Señales en ESP32-WROOM-32
* **Entradas analógicas:**
  * **MQ-2:** `GPIO 34` (ADC1_CH6) — sensible a GLP, propano, metano, humo.
  * **MQ-5:** `GPIO 35` (ADC1_CH7) — sensible a GLP, gas natural, iso-butano.
* **Salidas de señalización y control:**
  * **LED Verde (Normal/Operativo):** `GPIO 25`
  * **LED Rojo (Alerta de fuga):** `GPIO 23`
  * **Buzzer acústico activo:** `GPIO 19`
  * **Mitigación lógica (Extractor/Válvula):** `GPIO 26`
* **Líneas de instrumentación experimental:**
  * **Sincronización experimental (`STIMULUS_SYNC`):** `GPIO 27` (marca de tiempo exacta del estímulo para medir $I_1$ e $I_2$).
  * **Realimentación futura de actuador:** `GPIO 32` (reservado para sensor de corriente o flujo que confirme físicamente el extractor).

### 3.2 Acondicionamiento Eléctrico
* Los módulos sensores MQ funcionan a **$5\text{ V}$** en su calentador y circuito de carga.
* Para proteger las entradas ADC de **$3.3\text{ V}$** del ESP32, se diseñó un divisor de voltaje resistivo pasivo:
  $$\text{Sensor AO} \longrightarrow R_1 (10\text{ k}\Omega) \longrightarrow \text{Nodo ADC (GPIO 34/35)} \longrightarrow R_2 (20\text{ k}\Omega) \longrightarrow \text{GND}$$
  Factor de escala: $\frac{20}{10 + 20} = \frac{2}{3} \approx 0.667$. Un voltaje de $5\text{ V}$ se escala a un máximo seguro de $3.33\text{ V}$.
* **Uso exclusivo del pin AO:** No se utiliza el pin digital (DO) del módulo porque depende de un comparador analógico rígido (LM393) que oculta la dinámica de la señal. Se mide la señal analógica continua para calcular la deriva frente a la línea base.

### 3.3 Delimitación Metrológica: Prohibido hablar de ppm
* Los sensores semiconductores de óxido metálico ($\text{SnO}_2$) presentan **sensibilidad cruzada** ante temperatura, humedad relativa, alcoholes y otros hidrocarburos.
* **No reportamos ppm ni %LEL.** Se trabaja estrictamente con:
  1. Lectura ADC bruta (`raw`, rango $0 - 4095$).
  2. Línea base adquirida (`baseline`).
  3. Desviación relativa: $\Delta = \text{raw} - \text{baseline}$.

---

## 4. Lógica de Detección Provisional y Firmware

### 4.1 Umbrales Provisionales
* $\Delta < 150$: **NORMAL** (LED verde encendido, mitigación apagada).
* $150 \le \Delta \le 399$: **PRECAUCIÓN / WARNING** (Parpadeo de señalización, sin activación de corte crítico).
* $\Delta \ge 400$: **ALERTA** (LED rojo encendido, buzzer activo, línea de mitigación activada).

> [!NOTE]
> Estos umbrales son de carácter **experimental provisional pre-piloto**. No constituyen normas técnicas ni límites oficiales de explosividad de GLP.

### 4.2 Máquina de Estados del Firmware
El firmware ejecuta una máquina de estados estricta y determinista:
$$\text{BOOT} \rightarrow \text{WARMUP} \rightarrow \text{BASELINE\_ACQUIRE} \rightarrow \text{READY} \rightarrow \text{TRIAL\_ACTIVE} \rightarrow \text{ALERT\_ACTIVE} \rightarrow \text{WASHOUT} \rightarrow \text{FAULT}$$

* **Priorización de núcleos (ESP32 Dual Core):**
  * **Core 1 (Prioridad alta):** Bucle determinista de adquisición analógica, cálculo de $\Delta$ y lógica de decisión/mitigación local.
  * **Core 0 (Prioridad baja):** Conexión Wi-Fi, stack TCP/IP, cliente MQTT y formateo JSON de telemetría. La red no interfiere con el bucle de control.

---

## 5. Infraestructura IoT Virtualizada (Docker Desktop en Windows 11)

La infraestructura reproduce de forma reproducible el entorno distribuido en tres contenedores Linux:

```
[ ESP32 Físico ] 
      │ (Wi-Fi local)
      ▼
[ Host Windows 11 : Puerto 1883 ]
      │
      ▼
[ Contenedor: mep_net_proxy ] ──(Condiciones B1 / B2 / B3)──► [ Contenedor: mep_emqx ] (1883 interno)
                                                                 ▲           ▲
                                      (Puerto 1884 host directo) │           │
                                                                 │           ▼
                                                 [ Gemelo Digital ]   [ Contenedor: mep_decision_service ]
                                                 [ & Host Scripts ]   (Servicio central A1)
```

1. **`mep_emqx` (EMQX 5.3.2):** Broker MQTT de alto rendimiento. Expone el puerto `1884` al host y el puerto `18083` para su Web Dashboard.
2. **`mep_net_proxy` (Proxy de degradación):** Recibe las conexiones físicas del ESP32 en el puerto `1883`. Utiliza `iproute2` y Linux `tc netem` para inyectar condiciones artificiales de red:
   * **$B_1$ (Red Normal):** Tráfico limpio sin retardo inducido.
   * **$B_2$ (Red Degradada):** Inyección de latencia (RTT), jitter y porcentaje de pérdida de paquetes.
   * **$B_3$ (Red Interrumpida / Offline):** Pausa del contenedor del proxy (`docker pause`); simula caída completa del enlace Wi-Fi/Internet mientras el broker local sigue activo.
3. **`mep_decision_service`:** Servicio Python que suscribe la telemetría del ESP32 y envía la orden de actuación de vuelta, representando la arquitectura $A_1$.

---

## 6. Gemelo Digital 3D (Exposis Twin)

Diseñado con React, Three.js y WebSockets, representa un entorno gastronómico con múltiples estaciones de cocción y extracción mecánica.

### 6.1 Modo LIVE (`esp32-01`)
* Consume datos directos originados en el hardware físico:
  $$\text{MQ-2/5 reales} \rightarrow \text{ESP32} \rightarrow \text{Proxy:1883} \rightarrow \text{EMQX} \rightarrow \text{Twin Gateway} \rightarrow \text{WebSocket} \rightarrow \text{Canvas 3D}$$
* Muestra: valores ADC brutos, baseline, $\Delta$, estado de riesgo, arquitectura seleccionada y estado de conexión.
* **Regla estricta:** Si no hay sensor físico en el extractor, se muestra **«CONFIRMACIÓN FÍSICA: N/D»**. No se asume que el extractor físico giró.
* **Terminología correcta:** Se reporta **«Antigüedad de telemetría»** (tiempo transcurrido desde la última muestra recibida), no *«Latencia MQTT»*.

### 6.2 Modo SIMULATION (`demo-twin-01`)
* Dispositivo virtual independiente para demostraciones públicas seguras sin gas.
* Permite exhibir la respuesta 3D dinámica ante estados NORMAL, WARNING y ALERT.
* **Demostración estelar:** Escenario **$A_2 + B_3 + \text{ALERT}$**: se interrumpe la red ($B_3$) y se demuestra cómo la arquitectura edge mitiga localmente en la escena 3D, contrastándola con la parálisis que sufriría $A_1$.

---

## 7. Reporte de Avance Real: Los Cuatro Frentes

Cuando el docente o jurado pregunte: *«¿Qué han avanzado?»*, responder estructuradamente:

```
                                      AVANCE REAL DEL PROYECTO
                                                 │
          ┌───────────────────────┬──────────────┴──────────────┬────────────────────────┐
          ▼                       ▼                             ▼                        ▼
    1. ARQUITECTURA        2. INFRAESTRUCTURA             3. FIRMWARE Y             4. GEMELO DIGITAL
   Diseño comparativo      Stack Docker completo:         PROTOTIPO FÍSICO           Modo LIVE integrado
   formal A1 vs A2 bajo    EMQX, proxy degradación        ESP32 + MQ-2/5 acondic.,   con telemetría real y
   condiciones B1/B2/B3.   netem y backend central A1.    FreeRTOS y máquina estados. modo SIMULATION seguro.
```

1. **Frente 1 — Arquitectura Experimental:** Formalización del modelo comparativo $A_1$ (centralizado) vs $A_2$ (edge-autónomo) bajo tres estados de canal ($B_1, B_2, B_3$).
2. **Frente 2 — Infraestructura IoT:** Despliegue en Docker de EMQX 5.3.2, proxy de degradación con `tc netem` y servicio de decisiones con tests automatizados.
3. **Frente 3 — Prototipo Físico y Firmware:** ESP32 cableado con acondicionamiento resistivo para MQ-2 y MQ-5, lógica en FreeRTOS con aislamiento de núcleos, cálculo continuo de $\Delta$ y máquina de estados funcional.
4. **Frente 4 — Gemelo Digital 3D:** Interfaz en Three.js con integración completa WebSocket-MQTT, ya validada con telemetría en vivo del dispositivo físico `esp32-01`.

---

## 8. Depuración Real y Casos de Diagnóstico

Demostrar que el proyecto no es solo código teórico, sino que ha enfrentado retos físicos reales:

### Caso A: Fallo de Conexión por Conmutación Dinámica de IP (DHCP)
* **Síntoma:** El ESP32 arrojaba timeouts de conexión TCP con el broker MQTT a pesar de que Docker estaba saludable.
* **Diagnóstico:** La laptop cambió de IP en la red local (`192.168.1.205` $\rightarrow$ `192.168.1.4`) por renovación de concesión DHCP, mientras el firmware conservaba la IP anterior hardcodeada en su configuración previa.
* **Solución y Lección:** Se actualizó `mep_config_local.h` y se implementó un flujo desacoplado para configuración local sin comprometer credenciales en Git.

### Caso B: Verificación Eléctrica Aislada de los Sensores MQ
* **Acción:** Se programó un sketch de diagnóstico elemental independiente que omitía Wi-Fi, MQTT, RTOS y Docker.
* **Resultado:** Se comprobó que las lecturas analógicas variaban de forma continua y suave en el rango de cientos de cuentas ADC, descartando pines flotantes (0V) o entradas saturadas (4095).

### Caso C: Hipótesis de Deriva Térmica del Baseline
* **Hallazgo:** Inicialmente el firmware capturaba baselines de $\approx 882$ (MQ-2) y $\approx 1024$ (MQ-5). Tras un precalentamiento prolongado, la resistencia del sensor se estabilizó en lecturas más bajas, generando $\Delta$ negativos respecto al baseline inicial.
* **Postura técnica:** *«Nuestra hipótesis principal de investigación actual es que la fase de `BASELINE_ACQUIRE` se estaba ejecutando prematuramente durante la curva de calentamiento térmico del sensor. Estamos evaluando ventanas temporales de warm-up antes del prepiloto»*.

---

## 9. Metodología y Diseño Experimental

* **Pregunta de investigación:** ¿En qué medida una arquitectura edge-autónoma ($A_2$) mejora la continuidad operativa y reduce la latencia de mitigación frente a una arquitectura centralizada ($A_1$) en presencia de degradación y corte de red ($B_1, B_2, B_3$)?
* **Diseño:** Factorial $2 \times 3$, intra-sujeto (medidas repetidas), pareado y balanceado en bloques aleatorios.
* **Indicadores clave ($I_1$ a $I_8$):**
  * $I_1$: Latencia de decisión (tiempo desde cruce de umbral hasta emisión de la orden lógica).
  * $I_2$: Tiempo de respuesta total de mitigación.
  * $I_3$: Continuidad operativa ante degradación de canal.
  * $I_4$: Mitigación lógica (`I4_gpio_mitigation`) vs. confirmación física (`I4_physical_mitigation = NA`).
  * $I_5$: Tasa de falsas alarmas durante línea base.
  * $I_6$: Resiliencia ante desconexiones transitorias.
  * $I_7$: Rechazo de comandos inseguros o corruptos.
  * $I_8$: Tiempo de recuperación posfalla.
* **Fase de Pre-piloto:** Serie de 8 a 10 ensayos pareados para calibrar variabilidad, ajustar cronómetros de sincronización por hardware y afinar el protocolo antes del experimento masivo.
* **Tratamiento estadístico:** Pruebas de normalidad (Shapiro-Wilk); si no se cumple normalidad, pruebas no paramétricas (Wilcoxon pareado); prueba de McNemar para variables binarias de éxito; corrección de Holm para comparaciones múltiples y Modelos Lineales Mixtos (GLMM).

---

## 10. Protocolo de Seguridad en el Stand

> [!CAUTION]
> **Prohibición absoluta:** Bajo ninguna circunstancia se permitirá liberar gas combustible (GLP de balones o encendedores) ni encender llamas vivas dentro del recinto de EXPOSIS.
> 
> Si un visitante o evaluador solicita una prueba real con fuego o gas:
> *«Por estrictas normas de seguridad y ética experimental, una feria pública no es un recinto seguro para generar atmósferas explosivas deliberadas. Para demostrar la dinámica de alerta y mitigación contamos con el Gemelo Digital en modo SIMULATION, mientras que las pruebas físicas se ejecutan en un laboratorio con extracción y protocolos de venteo»*.

---

## 11. Guía de Interacción según el Tipo de Visitante

### 11.1 Visitante no Técnico / Público General
* **Tiempo estimado:** 20 a 40 segundos.
* **Tono:** Cotidiano, accesible, enfocado en el beneficio social.
* **Respuesta clave:**  
  *«Buenas tardes. Nuestro proyecto es un sistema inteligente de seguridad para cocinas de restaurantes que previene accidentes por fugas de gas. La gran ventaja frente a los sistemas comerciales es que no depende de que haya Internet: si el Wi-Fi se corta o se cae la red, el equipo toma la decisión por sí mismo en milésimas de segundo, corta el gas y activa la ventilación localmente»*.

### 11.2 Estudiante de Ingeniería de Sistemas / Software / Redes
* **Tiempo estimado:** 1 a 2 minutos.
* **Tono:** Técnico, detallado, enfocado en arquitectura y stack.
* **Respuesta clave:**  
  *«Hola. Estamos comparando dos paradigmas de IoT: uno centralizado mediado por broker y otro edge-autónomo. Tenemos un ESP32 con FreeRTOS donde aislamos la adquisición crítica en un núcleo y la pila de red MQTT en el otro. En la laptop corre un clúster Docker con EMQX y un proxy que inyecta latencia y descarte de paquetes usando Linux `netem`. Además, desarrollamos un Gemelo Digital en React y Three.js que recibe telemetría en tiempo real por WebSockets directamente desde el broker»*.

### 11.3 Estudiante de Ingeniería Mecatrónica / Electrónica
* **Tiempo estimado:** 1 a 2 minutos.
* **Tono:** Electrónico, metrológico, enfocado en acondicionamiento y sensores.
* **Respuesta clave:**  
  *«Hola. En el nodo físico usamos sensores MOS de $\text{SnO}_2$ (MQ-2 y MQ-5). Como operan a 5V, diseñamos un divisor resistivo pasivo (10kΩ y 20kΩ) para acoplar la señal a los 3.3V del ADC del ESP32. Tomamos la salida analógica (AO), no la digital, porque calculamos la deriva continua respecto de la línea base. Además, tenemos líneas reservadas de sincronización temporal precisa en GPIO 27 para medir latencias de actuación sin desfasajes de reloj»*.

### 11.4 Estudiantes de Otras Carreras (Industrial, Civil, Medicina, etc.)
* **Tiempo estimado:** 45 a 60 segundos.
* **Tono:** Operativo, gestión de riesgos, seguridad ocupacional.
* **Respuesta clave:**  
  *«Hola. En seguridad industrial y gestión de restaurantes, las fugas de gas son eventos de alto impacto. La mayoría de alarmas conectadas fallan si el router local se apaga o la red se satura. Nosotros diseñamos un sistema con 'cerebro local' para garantizar que las medidas de mitigación nunca queden desprotegidas por una falla en la infraestructura tecnológica del local»*.

### 11.5 Docentes e Investigadores
* **Tiempo estimado:** 2 a 3 minutos.
* **Tono:** Académico, metodológico, riguroso.
* **Respuesta clave:**  
  *«Estimado colega, el aporte de este trabajo radica en la evaluación experimental de la resiliencia arquitectónica en IoT crítico. Hemos estructurado un diseño factorial $2 \times 3$ pareado (arquitecturas centralizada vs. edge bajo condiciones de canal normal, degradado e interrumpido). Medimos 8 indicadores cuantitativos de latencia y confiabilidad. Para evitar sesgos metrológicos, no convertimos a ppm sin calibración previa, sino que analizamos la dispersión de los $\Delta$ brutos del ADC relativos al baseline térmico»*.

### 11.6 Respuesta Oficial para el Ing. José Gómez Avila
* **Tiempo estimado:** 2 a 4 minutos.
* **Tono:** Respetuoso, autocrítico, sumamente riguroso y transparente.
* **Discurso recomendado:**  
  *«Buenas tardes, Ingeniero Gómez. Desde la formulación inicial hemos avanzado en consolidar una plataforma experimental completa y reproducible en cuatro frentes:*
  1. *En **Arquitectura**, definimos formalmente las dos alternativas a contrastar ($A_1$ y $A_2$) y las tres condiciones de canal.*
  2. *En **Infraestructura**, implementamos el stack Docker con EMQX 5.3.2, el proxy de degradación controlada y el servicio de decisión centralizado.*
  3. *En **Firmware**, el ESP32 ejecuta una máquina de estados determinista, adquisición analógica de MQ-2 y MQ-5 mediante divisor resistivo, telemetría MQTT y control de actuación local.*
  4. *En el **Gemelo Digital**, construimos la visualización 3D con separación total entre el modo de simulación segura y el modo LIVE, habiendo verificado ya la llegada de telemetría real del dispositivo `esp32-01`.*

  *Durante las pruebas de integración física nos encontramos con problemas reales de ingeniería: resolvimos un fallo de conectividad TCP ocasionado por la renovación de la IP DHCP en la máquina host, y mediante sketches aislados verificamos que los sensores no sufrían saturación analógica. Actualmente, nuestra principal hipótesis técnica es que la línea base se estaba capturando antes de alcanzar la estabilidad térmica de los sensores, provocando deltas negativos, lo cual estamos corrigiendo en la rutina de calentamiento antes de lanzar el pre-piloto pareado.*

  *Lo que nos falta para cerrar el ciclo experimental formal es: completar la rutina de estabilización térmica del baseline, instrumentar el cronometraje monotónico en el bus de sincronización, y ejecutar los 8 a 10 trials del prepiloto para calibrar los parámetros definitivos del estudio»*.

---

## 12. Banco de Preguntas Difíciles (Pregunta & Respuesta Directa)

* **P: ¿El sensor MQ-2 mide GLP en partes por millón (ppm)?**  
  *R:* No en nuestro prototipo actual. Reportar ppm sin una curva de calibración de laboratorio y control de humedad/temperatura sería científicamente inválido; reportamos variaciones $\Delta$ sobre el ADC del microcontrolador.
* **P: ¿Ya demostraron estadísticamente que Edge es mejor que Centralizado?**  
  *R:* Aún no. Lo que tenemos listo y validado es la plataforma experimental que nos permitirá medir cuantitativamente esa diferencia en la siguiente fase.
* **P: ¿Por qué no provocan una fuga con un encendedor para que todos la veamos?**  
  *R:* Porque en un evento público no se justifica generar un riesgo de atmósfera inflamable. Para mostrar la respuesta del sistema usamos el modo SIMULATION; la validación de hardware se hace en condiciones controladas.
* **P: ¿El gemelo digital se inventa los datos del restaurante?**  
  *R:* En modo SIMULATION utiliza modelos matemáticos controlados para demostración didáctica; en modo LIVE refleja estrictamente las cuentas analógicas transmitidas por el ESP32 físico vía MQTT.
* **P: ¿Qué pasa si el extractor físico no enciende aunque el ESP32 mande la orden?**  
  *R:* El sistema actual evalúa la mitigación lógica (`I4_gpio_mitigation`). Hemos reservado el `GPIO 32` para añadir a futuro un sensor de corriente o flujo que confirme el encendido físico; mientras tanto, el gemelo digital reporta con honestidad: «CONFIRMACIÓN FÍSICA: N/D».
* **P: ¿Por qué usaron Docker para el broker en lugar de instalarlo directamente en Windows?**  
  *R:* Porque Docker nos permite encapsular el proxy de red con utilidades Linux de `tc netem` para inyectar retardo y pérdida de paquetes de forma programática y reproducible, algo que no es viable nativamente en Windows.

---

## 13. Decálogo de Rigor (Lo que NUNCA se debe decir en el stand)

1. ❌ *«Detecta exactamente 500 ppm de GLP»* $\rightarrow$ ✔️ *«Registra una variación de cuentas ADC respecto de su línea base»*.
2. ❌ *«El MQ-2 mide solo GLP y el MQ-5 solo gas natural»* $\rightarrow$ ✔️ *«Son sensores con sensibilidad cruzada a varios hidrocarburos»*.
3. ❌ *«Ya demostramos que nuestro sistema es el mejor del mercado»* $\rightarrow$ ✔️ *«Hemos construido la plataforma experimental para evaluar la hipótesis de resiliencia»*.
4. ❌ *«La latencia de red es de 5 milisegundos»* (cuando solo se mira la hora del paquete) $\rightarrow$ ✔️ *«La antigüedad de la telemetría en pantalla es de X segundos»*.
5. ❌ *«El extractor físico está ventilando»* (sin sensor de confirmación) $\rightarrow$ ✔️ *«La señal lógica de mitigación en el microcontrolador está activada»*.
6. ❌ *«Los umbrales 150 y 400 son normas técnicas internacionales»* $\rightarrow$ ✔️ *«Son umbrales provisionales establecidos para la calibración del pre-piloto»*.
7. ❌ *«Es una simple alarma para casa»* $\rightarrow$ ✔️ *«Es una arquitectura IoT distribuida con edge computing para entornos críticos»*.
8. ❌ Revelar contraseñas Wi-Fi, tokens o configuraciones privadas del laboratorio.
9. ❌ Intentar encender fuego o pulsar válvulas de gas en el stand.
10. ❌ Ocultar fallos o retos de depuración; explicarlos demuestra dominio técnico real.
