# Guía Rápida y Protocolo de Presentación Académica — MEP GLP-IoT

**Proyecto:** Sistema IoT de Detección Temprana y Mitigación de Fugas de GLP  
**Repositorio Vigente:** `mep-glp-iot` (Rama: `feat/exposis-digital-twin`)  
**Propósito:** Demostración en vivo ante el docente de la funcionalidad del software, brokers, proxies de red, matriz de simulación, evidencias empíricas y correspondencia con el paper científico.

---

## Declaración Previa de Rigor Científico (Obligatoria para la Exposición)

> [!IMPORTANT]
> - **Naturaleza de los Resultados Actuales:** Corresponden estrictamente a una **VALIDACIÓN FUNCIONAL DE SOFTWARE E INSTRUMENTACIÓN** ($N=1$ por condición factorial).
> - **Prototipo Físico:** El hardware físico (ESP32 con sensores MQ-2/MQ-5 y actuador fan) no se encuentra conectado durante esta demostración. Por consiguiente, **NO se presentan como resultados físicos definitivos**.
> - **Indicador $I_4$ de Mitigación Física:** Permanece **`NA` (No Disponible)** en todos los registros. Solo se reporta mitigación lógica ($I_4^{\text{gpio}}=1$, señal digital HIGH en GPIO26).
> - **Vocabulario Obligatorio:** Usar términos precisos como *"respuesta sintética del sensor"*, *"desviación ADC simulada"*, *"validación funcional de ruta crítica"*, *"continuidad observada"* y *"mitigación lógica"*. Prohibido usar *"concentración de gas en ppm"*, *"%LEL"* o afirmar *"superioridad estadística"*.
> - **Gemelo Digital 3D (`exposis_twin/`):** Subsistema didáctico de apoyo visual. No forma parte de la evidencia científica ni altera `experimental_results.csv`.

---

## Protocolo de Demostración Paso a Paso (10 Pasos)

### Paso 1: Abrir Docker Desktop
Verifique que el motor de Docker Desktop esté activo en Windows. El icono en la bandeja del sistema debe estar en verde ("Engine running").

### Paso 2: Ejecutar el Script de Inicio
Abra una terminal o haga doble clic en:
```bat
INICIAR_PRESENTACION.bat
```
Este script:
1. Comprueba y levanta Docker Desktop si estuviese detenido.
2. Inicia los contenedores `mep_emqx`, `mep_net_proxy` y `mep_decision_service`.
3. Valida la respuesta HTTP 200 del Dashboard en el puerto `18083`.
4. Ejecuta un smoke test MQTT comprobando los puertos `1883` (proxy) y `1884` (broker directo).
5. Muestra la tabla de contenedores activos.

*(Opcional de verificación previa: puede ejecutar `VERIFICAR_PRESENTACION.bat` para confirmar que los 10 componentes del sistema estén al 100%).*

### Paso 3: Mostrar Contenedores Activos (`docker ps`)
En la terminal o en Docker Desktop muestre al docente:
```powershell
docker ps --filter "name=mep_"
```
Señalar los 3 servicios fundamentales:
- **`mep_emqx`:** Broker MQTT v5.0 (Puertos 1884 directo, 18083 dashboard, 8083 ws).
- **`mep_net_proxy`:** Proxy de red con capacidad `NET_ADMIN` para inyección de retardo y pérdida (`tc netem`) y desconexión (`docker pause`).
- **`mep_decision_service`:** Motor de decisión centralizado (Arquitectura A1).

### Paso 4: Abrir el Dashboard EMQX
En el navegador abra:
```
http://localhost:18083
```
- Inicie sesión con el usuario `admin` y la credencial local configurada.
- Mostrar al docente las secciones clave:
  1. **Overview / Cluster:** Estado del broker, CPU, memoria y tasa de mensajes.
  2. **Clients:** Clientes conectados (verá `mep_decision_service` y los clientes de prueba).
  3. **Subscriptions:** Suscripción al tópico de telemetría `glp/+/telemetry`.

### Paso 5: Explicar la Arquitectura del Sistema (A1 vs A2)
Mostrar la figura de arquitectura ([`paper_artifacts/figures/Figure_1_System_Architecture.png`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/paper_artifacts/figures/Figure_1_System_Architecture.png)):
- **Arquitectura A1 (Centralizada):**  
  `Sensor/ADC` $\to$ `ESP32` $\to$ `MQTT Proxy (:1883)` $\to$ `EMQX` $\to$ `decision-service` $\to$ `EMQX` $\to$ `ESP32` $\to$ `Mitigación`.  
  *Vulnerabilidad:* Depende de la disponibilidad completa del enlace de red.
- **Arquitectura A2 (Edge-Autónoma):**  
  `Sensor/ADC` $\to$ `FreeRTOS Core 1 (Decisión local en microsegundos)` $\to$ `Mitigación lógica GPIO26`.  
  *Resiliencia:* MQTT se utiliza de forma **asíncrona** únicamente para telemetría, monitoreo y auditoría, desacoplado de la ruta crítica de actuación.

### Paso 6: Ejecutar la Matriz Experimental de Simulación
En vivo frente al docente, ejecute la matriz factorial $2 \times 3$ completa:
```powershell
.\.venv\Scripts\python.exe scripts/run_simulation_matrix.py
```
Observará la ejecución secuencial de las 6 condiciones:
1. `A1 + B1` (Normal)
2. `A1 + B2` (Degradada: +200 ms latencia, 50 ms jitter, 10% pérdida con `tc netem`)
3. `A1 + B3` (Ruta interrumpida: `docker pause mep_net_proxy`)
4. `A2 + B1` (Edge normal)
5. `A2 + B2` (Edge degradada)
6. `A2 + B3` (Edge con ruta de red interrumpida)

### Paso 7: Abrir el Resumen Cuantitativo
Abra el archivo generado:
```
evidence/02_simulation/simulation_summary.csv
```
*(También accesible como `evidence/simulation_summary.csv`)*.

Explicar la tabla de resultados funcionales obtenidos:

| Condición | $I_1$ Latencia Decisión | $I_2$ Tiempo Respuesta | $I_3$ Continuidad | $I_4$ Mitigación Lógica | $I_4$ Mitigación Física |
|:---:|:---:|:---:|:---:|:---:|
| **A1-B1** | $\approx 18.40$ ms | $\approx 71.60$ ms | **1** (Observada) | **1** (GPIO26 HIGH) | `NA` |
| **A1-B2** | $\approx 224.50$ ms | $\approx 277.70$ ms | **1** (Observada) | **1** (GPIO26 HIGH) | `NA` |
| **A1-B3** | **Timeout / NA** | **Timeout / NA** | **0** (Interrumpida) | **0** (No mitigó) | `NA` |
| **A2-B1** | $\approx 0.85$ ms | $\approx 54.05$ ms | **1** (Observada) | **1** (GPIO26 HIGH) | `NA` |
| **A2-B2** | $\approx 0.85$ ms | $\approx 54.05$ ms | **1** (Observada) | **1** (GPIO26 HIGH) | `NA` |
| **A2-B3** | $\approx 0.85$ ms | $\approx 54.05$ ms | **1** (Observada) | **1** (GPIO26 HIGH) | `NA` |

### Paso 8: Comparar Evidencias Clave (A1-B3 vs A2-B3)
Abra simultáneamente los artefactos gráficos generados:
1. **Falla de A1 ante corte de ruta:** [`evidence/02_simulation/A1_B3/screenshot.png`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/evidence/02_simulation/A1_B3/screenshot.png)
   - Explicar: Al pausar el proxy de red (`mep_net_proxy`), la telemetría no llega al servicio central; se produce timeout ($>1000$ ms) y el bucle de control no se completa ($I_3=0, I_4=0$).
2. **Resiliencia de A2 ante el mismo corte:** [`evidence/02_simulation/A2_B3/screenshot.png`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/evidence/02_simulation/A2_B3/screenshot.png)
   - Explicar: A pesar de que el proxy está pausado y la telemetría remota falla, la decisión se toma en el microcontrolador en $0.85$ ms y la señal de mitigación se activa en $54.05$ ms ($I_3=1, I_4=1$).
3. Mostrar los archivos de auditoría dentro de cada carpeta:
   - `trial.csv` (Esquema maestro congelado de 53 columnas).
   - `events.jsonl` (Traza de eventos con marcas temporales).
   - `docker_state.txt` (Estado real capturado del daemon Docker y `qdisc`).

### Paso 9: Mostrar Figuras y Tablas del Paper
Abrir las figuras normativas de publicación:
- **Figura 7 (Comparación de Latencia):** [`paper_artifacts/figures/Figure_7_Decision_Latency_Comparison.png`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/paper_artifacts/figures/Figure_7_Decision_Latency_Comparison.png)  
  Visualiza la escala logarítmica demostrando cómo A1 se degrada con la red mientras A2 permanece constante.
- **Figura 9 (Continuidad Operacional):** [`paper_artifacts/figures/Figure_9_Operational_Continuity.png`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/paper_artifacts/figures/Figure_9_Operational_Continuity.png)  
  Muestra el $100\%$ de continuidad observada en A2 bajo B1, B2 y B3, frente a la caída a 0 en A1-B3.
- **Tablas LaTeX:** [`paper_artifacts/tables/README_TABLES.md`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/paper_artifacts/tables/README_TABLES.md)  
  Tablas I (Hardware), II (Factorial $2 \times 3$), III (Métricas) y IV (Plantilla de resultados físicos).

### Paso 10: Relación con el Paper y Estado del Prototipo Físico
Concluir la presentación explicando la correlación con el documento:
- Los resultados de la simulación demostraron que el software, la orquestación de red y la instrumentación de métricas están plenamente desarrollados.
- **Pinout verificado en firmware ([`firmware/include/protocol.h`](file:///c:/Users/villa/Downloads/MEP_GLPIoT_PrePiloto_v1.0/firmware/include/protocol.h)):**
  - MQ-2 AO $\to$ GPIO34
  - MQ-5 AO $\to$ GPIO35
  - LED Verde $\to$ GPIO25
  - LED Rojo $\to$ GPIO23
  - Buzzer $\to$ GPIO19
  - Mitigación (Fan) $\to$ GPIO26
  - Sincronización Estímulo $\to$ GPIO27
  - Feedback Actuador $\to$ GPIO32
  *(Se descontinuó GPIO18 de versiones antiguas)*.
- **Siguiente Fase:** Conectar el nodo físico ESP32 en banco de pruebas con cámara de gas sellada, ejecutar el pre-piloto formal para calibrar $\Delta$ ADC real y medir con tacómetro/corriente el feedback físico ($I_4^{\text{phy}}$).

---

## Apoyo Visual Opcional: Gemelo Digital 3D (30–45 segundos)

El Gemelo Digital cuenta con dos fuentes de telemetría seleccionables en la interfaz:

### Opción A: Modo Simulación (Datos Sintéticos para Demostración Didáctica)
1. Ejecute: `exposis_twin\START_EXPOSIS.bat`
2. En el navegador se abrirá `http://localhost:5173`.
3. Muestre el modelo 3D del entorno comercial (cocina con sensores y extractor).
4. Cambie interactivamente entre **NORMAL**, **PRECAUCIÓN** (halo ámbar) y **ALERTA** (halo rojo y extractor activo).
5. Enfatice ante el docente:
   > *"Esta animación 3D es una representación visual didáctica complementaria. La evidencia científica del proyecto reside exclusivamente en los registros instrumentados de Docker, MQTT y los CSV experimentales."*

### Opción B: Modo LIVE (Telemetría Directa de Hardware Real por Cable USB)
Si desea demostrar la lectura en tiempo real del ESP32 físico conectado al PC:
1. Conecte el ESP32 al puerto USB (detectado en `COM5`).
2. Abra una terminal o haga doble clic en:
   ```bat
   INICIAR_TELEMETRIA_USB.bat
   ```
   *El puente USB leerá las lecturas analógicas reales del ESP32 a 115200 baudios y las publicará directamente en el broker EMQX (`127.0.0.1:1884`).*
3. En la interfaz web del Gemelo Digital (`http://localhost:5173`), en la esquina inferior derecha, seleccione **LIVE**.
4. La cabecera superior encenderá el indicador verde esmeralda:
   `● LIVE — ESP32-01 (HARDWARE REAL)`
5. En pantalla se visualizarán los valores reales de los canales analógicos ADC (MQ-2 en GPIO34 y MQ-5 en GPIO35). Al aplicar gas o acercar un encendedor/alcohol, la desviación $\Delta$ se elevará en vivo y el gemelo digital responderá en tiempo real.
6. Para cerrar el gemelo al finalizar: `exposis_twin\STOP_EXPOSIS.bat`.

---

## Guion de Tiempos Recomendado (Total: ~7 a 8 minutos)

| Bloque | Contenido | Tiempo sugerido |
|---|---|:---:|
| **1. Arquitectura** | Explicar A1 vs A2 y escenarios B1, B2, B3 | 45 s |
| **2. Gemelo Digital** | Apoyo visual didáctico en 3D (estados de riesgo) | 30–45 s |
| **3. Infraestructura** | `docker ps` y Dashboard EMQX (puertos 1883, 1884, 18083) | 45 s |
| **4. Simulación** | Ejecución en vivo de `run_simulation_matrix.py` | 2 min |
| **5. Evidencias** | Comparación gráfica A1-B3 vs A2-B3 (`screenshot.png`) | 45 s |
| **6. Resultados** | Análisis de `simulation_summary.csv` ($I_1, I_2, I_3, I_4$) | 1 min |
| **7. Paper** | Figuras 7 y 9, tablas normativas LaTeX | 30 s |
| **8. Cierre** | Estado del firmware físico y próxima fase experimental | 20 s |
