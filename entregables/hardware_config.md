# MEP GLP-IoT — Documentación de Configuración de Hardware (Entregable 01)

**Proyecto:** Arquitectura IoT edge-autónoma basada en MQTT y virtualización con Docker para detección y mitigación de fugas de GLP  
**Dispositivo Identificador (`MEP_DEVICE_ID`):** `esp32-01`  
**Puerto Serial Host (Windows 11):** `COM5` (`Silicon Labs CP210x USB to UART Bridge`, 115200 baudios)  
**Rama / Firmware:** `feat/exposis-digital-twin` (PlatformIO `espressif32`, board `esp32dev`, framework `arduino`)  
**Host IP (Broker/Proxy Endpoint):** `192.168.1.34:1883` (`mep_net_proxy` $\rightarrow$ `mep_emqx:1883`)

---

## 1. Listado de Componentes Físicos Instrumentados

| N° | Componente | Modelo / Especificación | Cantidad | Función Experimental |
|:---|:---|:---|:---:|:---|
| 1 | Microcontrolador | ESP32-WROOM-32 DevKit V1 (Dual-core Xtensa LX6 @ 240 MHz) | 1 | Adquisición ADC (Core 1), FSM determinista, cliente Wi-Fi/MQTT (Core 0) y reloj monotónico (`esp_timer_get_time()`) |
| 2 | Sensor de Gas Principal | Módulo MQ-5 ($\text{SnO}_2$) | 1 | Detección de GLP / Gas natural (lectura analógica cruda 12 bits) |
| 3 | Sensor de Gas Secundario | Módulo MQ-2 ($\text{SnO}_2$) | 1 | Detección complementaria de propano/butano/humo (lectura analógica cruda 12 bits) |
| 4 | Divisores Resistivos | $R_1 = 10\text{ k}\Omega$, $R_2 = 20\text{ k}\Omega$ ($\pm 5\%$, $1/4\text{ W}$) | 2 pares | Acondicionamiento de señal de $5.0\text{ V}$ a $\approx 3.33\text{ V}$ ($V_{ADC} = V_{AO} \cdot \frac{20}{10+20} = 0.667\,V_{AO}$) |
| 5 | Indicador Visual Normal | LED Verde $5\text{ mm}$ + resistencia serie $220\,\Omega$ | 1 | Señalización física de estado `RISK_NORMAL` |
| 6 | Indicador Visual Alerta | LED Rojo $5\text{ mm}$ + resistencia serie $220\,\Omega$ | 1 | Señalización física de estados `RISK_WARNING` (parpadeo) y `RISK_ALERT` (fijo) |
| 7 | Alarma Acústica | Buzzer activo $3.3 - 5\text{ V}$ DC | 1 | Señalización sonora local en estado `RISK_ALERT` |
| 8 | Salida de Mitigación | Salida digital `GPIO26` (`PIN_MITIGATION_FAN`) | 1 | Conmutación lógica de mitigación (`I4_gpio_mitigation`); actuador físico independiente pendiente (`I4_physical_mitigation = NA`) |
| 9 | Sincronización de Estímulo | Entrada `GPIO27` (`PIN_STIMULUS_SYNC`, `INPUT_PULLUP`) | 1 | Captura de marca temporal monotónica $t_{\text{stimulus}}$ ($\mu\text{s}$) por interrupción o disparo sincronizado |
| 10 | Alimentación y Montaje | Protoboard 830 puntos + cables Dupont + cable Micro-USB de datos | 1 set | Alimentación de $5\text{ V}$ en `VIN` para calefactores de sensores MQ y $3.3\text{ V}$ para lógica del ESP32 |

---

## 2. Asignación Oficial de Pines (Pinout Congelado en `firmware/include/protocol.h`)

| Señal | Macro en Firmware | GPIO ESP32 | Canal / Dirección | Nivel / Notas |
|:---|:---|:---:|:---|:---|
| Salida analógica MQ-2 | `PIN_MQ2_ADC` | **GPIO 34** | `ADC1_CH6` (`INPUT`) | Vía divisor $10\text{ k}\Omega / 20\text{ k}\Omega$; rango $0 - 4095$ cuentas |
| Salida analógica MQ-5 | `PIN_MQ5_ADC` | **GPIO 35** | `ADC1_CH7` (`INPUT`) | Vía divisor $10\text{ k}\Omega / 20\text{ k}\Omega$; rango $0 - 4095$ cuentas |
| LED Verde (Normal) | `PIN_LED_GREEN` | **GPIO 25** | `OUTPUT` | `HIGH` en `RISK_NORMAL` |
| LED Rojo (Precaución/Alerta)| `PIN_LED_RED` | **GPIO 23** | `OUTPUT` | Parpadeo $250\text{ ms}$ en `WARNING`, `HIGH` fijo en `ALERT` |
| Buzzer Activo | `PIN_BUZZER` | **GPIO 19** | `OUTPUT` | `HIGH` en `RISK_ALERT` |
| Mitigación Lógica | `PIN_MITIGATION_FAN` | **GPIO 26** | `OUTPUT` | `HIGH` en `RISK_ALERT`; registra `t_actuation_gpio_us` |
| Sincronización Estímulo | `PIN_STIMULUS_SYNC` | **GPIO 27** | `INPUT_PULLUP` | Flanco de bajada (`FALLING`) / comando sincronizado; registra `t_stimulus_us` |
| Feedback de Actuador | `PIN_ACTUATOR_FB` | **GPIO 32** | `INPUT` | Reservado para sensor independiente futuro (`I4_physical_mitigation = NA`) |
| Alimentación Calefactores | `VCC` (MQ-2 / MQ-5) | **VIN (5V)** | Alimentación | Alimentado desde bus USB de $5\text{ V}$ |
| Referencia Común | `GND` | **GND** | Tierra común | Unión de tierras de sensores, divisores, indicadores y ESP32 |

---

## 3. Parámetros de Firmware y Software Contenerizado

- **Resolución ADC:** 12 bits ($0 - 4095$ cuentas), período de muestreo `SENSOR_PERIOD_MS = 100 ms` ($10\text{ Hz}$).
- **Umbrales Provisionales Pre-piloto:**
  - `TH_WARNING_DELTA = 150.0` cuentas ADC sobre el baseline adquirido.
  - `TH_ALERT_DELTA = 400.0` cuentas ADC sobre el baseline adquirido.
- **Separación de Núcleos (FreeRTOS):**
  - `Core 1 (SENSOR_CORE)`: Tarea `mep_sensor` (prioridad 3) — lectura ADC, detección de fallos de sensor, evaluación local A2, control de salidas GPIO y marcas temporales con `esp_timer_get_time()`.
  - `Core 0 (COMM_CORE)`: Tarea `mep_comm` (prioridad 1) — gestión de Wi-Fi, cliente MQTT (`256dpi/MQTT` v2.5.2 con soporte QoS 1), recepción de comandos en `glp/esp32-01/command` y `glp/esp32-01/config`, y publicación de `telemetry` (QoS 0), `ack` (QoS 1) y `status` (QoS 1).
- **Infraestructura Docker (`docker/docker-compose.yml`):**
  - `mep_emqx`: Broker EMQX `5.3.2` (puerto `1884` hacia host, `18083` dashboard).
  - `mep_net_proxy`: Contenedor Linux con `iproute2` (`tc netem`) en puerto `1883` (única ruta de entrada del ESP32).
  - `mep_decision_service`: Servicio centralizado de decisión en Python para evaluar la arquitectura `A1_CENTRALIZED`.
