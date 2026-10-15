# Gemelo Digital 3D — EXPOSIS 2026
## Detección y Mitigación de Fugas de GLP en Entornos Comerciales

Este subproyecto implementa el Gemelo Digital interactivo para la presentación de feria científica y validación del Proyecto de Pre-Piloto GLP-IoT.

---

### 1. Arquitectura de Integración

```text
                  [Navegador Web / Stand Feria]
                               │
                       WebSocket (8765)
                               ▼
            ┌──────────────────────────────────────┐
            │       Twin Gateway (Python 3.10)     │
            │   - ws_server.py (Broadcast JSON)    │
            │   - simulator.py (demo-twin-01)      │
            │   - mqtt_adapter.py (LIVE Observer)  │
            └──────────────────┬───────────────────┘
                               │
                       MQTT READ-ONLY (1884)
                               ▼
┌──────────────────────────────────────────────────────────────┐
│                    Docker Compose Stack                      │
│                                                              │
│  [mep_emqx] ── 1883 ── [mep_decision_service (A1)]          │
│      ▲                                                       │
│      │ 1883                                                  │
│  [mep_net_proxy] (Simulación de retardos B1/B2/B3)          │
│      ▲                                                       │
│      │ 1883                                                  │
│  [ESP32 Físico] (Ruta experimental independiente)            │
└──────────────────────────────────────────────────────────────┘
```

---

### 2. Puertos y Servicios

| Puerto | Servicio | Protocolo | Descripción |
|---|---|---|---|
| **5173** | Frontend 3D | HTTP | Interfaz React 18, Three.js, R3F y Dashboard 16:9 |
| **8765** | Twin Gateway | WebSocket | Transmisión de estados `TwinSnapshot` bidireccional |
| **1884** | EMQX Directo | MQTT | Puerto de supervisión pasiva y sólo-lectura del gemelo |
| **1883** | Network Proxy | MQTT | Ruta experimental del ESP32 a través de Toxiproxy |
| **18083**| EMQX Dashboard| HTTP | Consola de administración de EMQX (`admin`/`public`) |

---

### 3. Modos Operativos e Invariantes de Seguridad

#### 3.1 Modo SIMULACIÓN (`SIMULATION`)
- **Identidad Fija:** `demo-twin-01` (completamente aislado del hardware físico).
- **Controles Activos:** Permite conmutar arquitecturas (**A1 Centralizado** vs **A2 Edge Autónomo**), perfiles de red (**B1 Ideal**, **B2 Degradada**, **B3 Corte**) y niveles de riesgo (**NORMAL**, **PRECAUCIÓN**, **ALERTA**).
- **Parámetros B2:** Presenta delay objetivo (200 ms), jitter (50 ms) y pérdida (10 %) etiquetados explícitamente como `PARÁMETROS DEMOSTRATIVOS`.
- **Resiliencia Edge demostrada:** Ante corte de red B3 en ALERTA, la arquitectura A2 conserva la mitigación lógica local mientras que la ruta centralizada A1 falla.

#### 3.2 Modo EN VIVO (`LIVE`)
- **Identidad Observada:** `esp32-01`.
- **Estrictamente Sólo-Lectura:** El Gateway **NO** expone métodos para publicar comandos a `glp/esp32-01/command` ni configuración a `glp/esp32-01/config`.
- **Degradación Honesta (B3 LIVE):** Si el ESP32 deja de enviar telemetría fresca, el sistema marca `telemetryFresh = false` y `localStateObservable = false`. Jamás infiere que el ventilador físico esté encendido sin evidencia física.

#### 3.3 Confirmación Física
- El campo `physicalMitigation` permanece permanentemente en `null` (visualizado como `CONFIRMACIÓN FÍSICA: N/D`) dado que la etapa de potencia y tacómetro/sensor de flujo físico independiente no están instalados.

#### 3.4 Disclaimers Científicos
- Umbrales de riesgo rotulados como: `Umbrales provisionales pre-piloto` (150 ADC / 400 ADC).
- Queda prohibida la exhibición de ppm, %LEL, CFD o probabilidades arbitrarias de explosión.

---

### 4. Guía de Ejecución Rápida

#### 4.1 Iniciar el Gemelo Digital
Ejecutar desde la raíz del proyecto o desde `exposis_twin/`:
```bat
exposis_twin\START_EXPOSIS.bat
```
El script comprobará la salud de Docker, iniciará el Twin Gateway en background, compilará y servirá el frontend, y abrirá automáticamente el navegador en `http://localhost:5173`.

#### 4.2 Detener el Gemelo Digital
```bat
exposis_twin\STOP_EXPOSIS.bat
```
Detiene limpiamente el frontend Vite y el gateway Python sin alterar los contenedores Docker ni borrar volúmenes de base de datos.

---

### 5. Guion de Demostración para Feria Científica (3 minutos)

1. **Minuto 1: Presentación del Entorno Comercial y Línea Base (NORMAL)**
   - Vista 3D de la cocina del restaurante: 3 estaciones de cocción, sensor central MQ-2/MQ-5 y extractor.
   - Demostrar que el sensor opera en estado verde `NORMAL` con línea base calibrada (~800/900 cuentas ADC).
   - Explicar la diferencia entre telemetría observada y decisión local.

2. **Minuto 2: Simulación de Evento de Fuga y Mitigación Lógica (WARNING → ALERT)**
   - Pulsar `PRECAUCIÓN (WARNING)`: La estación 2 emite halo ámbar pulsante; el sensor reporta deltas > 150.
   - Pulsar `ALERTA (ALERT)`: Delta supera 400; el LED del sensor parpadea en rojo; el extractor se activa visualmente en mitigación lógica.
   - Destacar la etiqueta obligatoria: `CONFIRMACIÓN FÍSICA: N/D`.

3. **Minuto 3: Resiliencia Edge ante Fallas de Red (B1 → B2 → B3)**
   - Cambiar a `B2`: Mostrar los parámetros demostrativos (latencia 200 ms, pérdida 10 %).
   - Cambiar a `B3 (Corte Total)`:
     - En **A2 Edge**: Explicar que la mitigación local sigue activa porque la regla corre en el microcontrolador.
     - Cambiar a **A1 Centralizado**: Demostrar que la ruta de decisión se rompe y el actuador no recibe órdenes.
   - Pulsar `Restablecer`: La escena vuelve a B1 / NORMAL / A2.
