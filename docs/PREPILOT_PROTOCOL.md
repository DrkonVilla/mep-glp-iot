# MEP GLP-IoT — Protocolo Experimental de Prepiloto Físico
**Guía Metodológica — Entregables 6, 7, 8, 9, 10**
**Proyecto:** Arquitectura IoT edge-autónoma basada en MQTT y virtualización con Docker para detección y mitigación de fugas de GLP  

---

## 1. Justificación y Objetivos del Prepiloto

El prepiloto físico no tiene por objetivo inicial demostrar superioridad estadística de la arquitectura edge (A2), sino caracterizar el comportamiento estocástico y físico del banco de pruebas antes de congelar los parámetros definitivos:
1. Determinar el tiempo de calentamiento (*warm-up*) requerido por los sensores MQ-2 y MQ-5 para alcanzar estabilidad térmica.
2. Establecer el protocolo reproducible de adquisición del baseline dinámico.
3. Medir la tasa basal de falsas alarmas ($I_5$) sin presencia de gas.
4. Determinar la duración mínima de venteo (*washout duration*) entre ensayos consecutivos.
5. Calibrar científicamente la severidad del canal degradado B2 para satisfacer la relación de orden $B_1 < B_2 < B_3$.
6. Validar la integridad de los registros seriales y la sincronización de reloj monotónico en microsegundos.

---

## 2. Entregable 6: Caracterización del Warm-up de MQ-2 y MQ-5

### 2.1 Fundamento
Los sensores basados en dióxido de estaño ($\text{SnO}_2$) requieren calentar su resistencia interna a aproximadamente 300--400 °C para operar en la región de quimisorción óptima de oxígeno. Al encenderse, presentan una deriva pronunciada y oscilaciones térmicas.

### 2.2 Procedimiento
1. Conectar el nodo ESP32 al puerto USB del host sin aplicar ningún gas.
2. Iniciar el script de muestreo de calentamiento:
   ```powershell
   .\.venv\Scripts\python scripts/log_warmup.py --port COM5 --duration 1800 --output evidence/03_sensor_characterization/sensor_warmup.csv
   ```
3. Registrar cada segundo:
   `elapsed_s`, `mq2_raw`, `mq5_raw`
4. Criterio formal de estabilización:
   $$\left| \frac{\Delta x}{\Delta t} \right| \le 3 \text{ cuentas ADC / minuto} \quad \text{durante } 5 \text{ minutos consecutivos}$$
5. Generar las curvas temporales:
   - MQ-2 ADC vs tiempo
   - MQ-5 ADC vs tiempo
6. Justificación para el paper:
   > *"Baseline acquisition was performed strictly after the sensor output satisfied the predefined stability criterion ($|\Delta x / \Delta t| \le 3\text{ ADC/min}$), observed at $t \ge t_{stable}$."*

---

## 3. Entregable 7: Adquisición del Baseline Dinámico

Una vez alcanzada la estabilización térmica:
$$\text{WARM-UP} \longrightarrow \text{Criterio de Estabilidad} \longrightarrow \text{BASELINE\_ACQUIRE}$$

### 3.1 Formulación Matemática
Durante una ventana de observación basal $W_b = 30$ segundos ($n = 300$ muestras a 10 Hz):
$$b_i = \frac{1}{n} \sum_{k=1}^{n} x_{i,k}$$
$$\sigma_{b,i} = \sqrt{\frac{1}{n-1} \sum_{k=1}^n (x_{i,k} - b_i)^2}$$

Posteriormente, durante el ensayo, cada lectura analógica cruda $x_{i}(t)$ se procesa como:
$$\Delta_i(t) = x_i(t) - b_i$$

### 3.2 Clasificación de Riesgo Binarizada
El riesgo del sistema se evalúa mediante la envolvente máxima de ambos sensores:
$$\Delta_{\max}(t) = \max(\Delta_{MQ-2}(t), \Delta_{MQ-5}(t))$$

- **NORMAL:** $\Delta_{\max} < 150 \text{ cuentas ADC}$
- **WARNING:** $150 \le \Delta_{\max} < 400 \text{ cuentas ADC}$
- **ALERT:** $\Delta_{\max} \ge 400 \text{ cuentas ADC}$

---

## 4. Entregable 8: Verificación Basal de Falsas Alarmas ($I_5$)

Antes de introducir cualquier estímulo de gas:
1. Mantener el sistema en condición basal en aire limpio durante 30 minutos continuos.
2. Registrar la secuencia de estados periódicamente.
3. Cualquier transición a `WARNING` o `ALERT` en ausencia de gas se cataloga como evento candidato a falsa alarma.
4. Métrica formal:
   $$I_5 = \frac{N_{\text{false\_alerts}}}{N_{\text{observations}}}$$
   o tasa temporal de alarmas espurias por hora ($\text{FA/h}$).

---

## 5. Entregable 9: Prepiloto Físico Pareado ($8-10$ Bloques)

### 5.1 Estructura Factorial Pareada
Se ejecutarán entre 8 y 10 bloques pareados siguiendo el orden aleatorizado generado en `config/trial_schedule_prepilot.csv`:
- Bloque 1 ($B_1$): $A_1 \to \text{Washout} \to A_2$
- Bloque 2 ($B_1$): $A_2 \to \text{Washout} \to A_1$
- Bloque 3 ($B_2$): $A_1 \to \text{Washout} \to A_2$
- Bloque 4 ($B_2$): $A_2 \to \text{Washout} \to A_1$
- Bloque 5 ($B_3$): $A_1 \to \text{Washout} \to A_2$
- Bloque 6 ($B_3$): $A_2 \to \text{Washout} \to A_1$

### 5.2 Protocolo de Washout (Venteo)
1. Tras alcanzar la condición de mitigación, retirar el aplicador de gas.
2. Mantener encendida la extracción / ventilación forzada.
3. Duración estándar de venteo: $t_{\text{washout}} \ge 120$ segundos.
4. Verificación de retorno basal: El siguiente ensayo solo puede iniciar si:
   $$\Delta_{MQ-2} < 30 \text{ cuentas} \quad \text{y} \quad \Delta_{MQ-5} < 30 \text{ cuentas}$$
   Si no se cumple, esperar 60 segundos adicionales o registrar `ERR_02_INCOMPLETE_WASHOUT`.

---

## 6. Entregable 10: Selección Científica y Congelamiento de B2

### 6.1 Principio de Severidad Intermedia
La condición degradada B2 debe satisfacer conceptual y empíricamente:
$$B_1 < B_2 < B_3 \quad \text{en severidad del canal}$$

- **$B_1$ (Ideal):** RTT típico Wi-Fi local $\approx 2 - 15$ ms; pérdida $\approx 0\%$.
- **$B_3$ (Interrumpido):** Pérdida de paquetes $= 100\%$; RTT $= \infty$ (desconexión total de ruta).
- **$B_2$ (Degradado):** Debe inducir degradación medible en la latencia sin equivaler a una desconexión permanente.

### 6.2 Parámetros Demostrativos vs. Definitivos
- **Valores demostrativos iniciales (pre-piloto):**
  - Retardo medio: $200$ ms
  - Jitter: $50$ ms (distribución normal)
  - Pérdida de paquetes: $10\%$
- **Ajuste empírico post-prepiloto:**
  Tras ejecutar los ensayos del prepiloto, se medirá la tasa de retransmisión de MQTT QoS 1. Si el $10\%$ de pérdida causa desconexiones del socket TCP de la pila LwIP del ESP32 por rebase de ventana, se ajustará a una pérdida menor ($3-5\%$) para mantener el enlace TCP abierto mientras se degrada el retardo de aplicación.
- **Regla de congelamiento:** Los parámetros de $B_2$ quedarán congelados documentalmente antes de iniciar el primer ensayo del experimento definitivo (`EXP`), garantizando que no se alteren retrospectivamente.
