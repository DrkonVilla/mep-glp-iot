# MEP GLP-IoT — Checklist y Guía de Recuperación Experimental
**Procedimiento Operativo Estándar — Entregable 5**
**Proyecto:** Arquitectura IoT edge-autónoma basada en MQTT y virtualización con Docker para detección y mitigación de fugas de GLP  

---

## 1. Procedimiento de Integración del Hardware (ESP32)

Cuando se vuelva a conectar el microcontrolador ESP32 al banco experimental, seguir estrictamente la siguiente secuencia antes de cualquier disparo de gas:

### Paso 1: Detección del Puerto Serial
Comprobar el puerto COM asignado por el sistema operativo Windows:
```powershell
.\.venv\Scripts\pio.exe device list
```
o mediante PowerShell nativo:
```powershell
[System.IO.Ports.SerialPort]::GetPortNames()
```
*Resultado esperado:* Puerto serial disponible (usualmente `COM5`).

---

### Paso 2: Verificación de Configuración Local y Seguridad de Credenciales
Comprobar que el archivo local existe y apunta al broker/proxy correcto:
```powershell
Select-String -Path .\firmware\include\mep_config_local.h -Pattern "MEP_WIFI_SSID","MEP_MQTT_HOST"
```
> [!CAUTION]
> **Norma de Seguridad:** Nunca incluir credenciales Wi-Fi reales, contraseñas ni tokens en el repositorio Git ni en el texto del paper. El archivo `mep_config_local.h` debe permanecer siempre ignorado en `.gitignore`.

---

### Paso 3: Compilación y Carga de Firmware
Compilar la imagen de producción y subir al microcontrolador:
```powershell
.\.venv\Scripts\pio.exe run -d firmware -e esp32dev -t upload --upload-port COM5
```
*Resultado esperado:* `[SUCCESS] Took ... seconds`.

---

### Paso 4: Monitor Serial Monotónico
Abrir el monitor para verificar la inicialización de FreeRTOS, ADC y temporizador monotónico:
```powershell
.\.venv\Scripts\pio.exe device monitor --port COM5 --baud 115200
```
*Trazas esperadas:*
```
[BOOT] MEP GLP-IoT Node initializing...
[TIME] Hardware monotonic timer esp_timer_get_time() ACTIVE.
[WIFI] Connected to AP. IP: 192.168.x.x
[MQTT] Connected to Proxy 192.168.x.x:1883. Client ID: mep_esp32-01
```

---

### Paso 5: Verificación en el Broker EMQX (Docker)
Comprobar que el broker MQTT reconoce la sesión activa del nodo:
```powershell
docker exec mep_emqx emqx ctl clients list | Select-String "esp32-01"
```
*Resultado esperado:* `mep_esp32-01` listado con estado conectado (`connected: true`).

---

## 2. Criterio de Aceptación Pre-Experimental (Checklist 9/9)

No avanzar a ningún ensayo físico hasta verificar el cumplimiento simultáneo de los 9 criterios:

| N° | Componente / Subsistema | Estado Requerido | Comando / Método de Verificación | Estado |
|:---|:---|:---|:---|:---:|
| 1 | **ESP32 Microcontrolador** | Conectado y responsivo | `pio device list` detecta puerto COM activo | [ ] |
| 2 | **Sensor MQ-2** | Calentando / ADC activo | Cuentas crudas en rango $200 - 3500$ en aire limpio | [ ] |
| 3 | **Sensor MQ-5** | Calentando / ADC activo | Cuentas crudas en rango $200 - 3500$ en aire limpio | [ ] |
| 4 | **Conectividad Wi-Fi** | Enlace RSSI $\ge -70$ dBm | Log serial confirma IP asignada | [ ] |
| 5 | **Proxy de Deterioro** | Activo en puerto 1883 | `Test-NetConnection 127.0.0.1 -Port 1883` = True | [ ] |
| 6 | **Broker EMQX** | Up (healthy) en 1884 | `Test-NetConnection 127.0.0.1 -Port 1884` = True | [ ] |
| 7 | **Servicio de Decisión** | Up en contenedor Docker | `docker logs mep_decision_service` muestra escucha | [ ] |
| 8 | **Reloj Monotónico** | Dominio microsegundos | Marcas $t_{\text{stim}}, t_{\text{thr}}, t_{\text{dec}}$ en firmware | [ ] |
| 9 | **Pipeline de Logging** | Listo para capturar | `scripts/log_trial.py` recibe y valida `TRIAL_SUMMARY` | [ ] |

---

## 3. Protocolo de Seguridad en Laboratorio

1. **Ventilación Forzada Activa:** Verificar que la campana extractora o ventilación del recinto esté encendida antes de abrir cualquier válvula o aplicador de gas.
2. **Estímulo Físico Controlado:** Aplicar pulsos controlados bajo protocolo seguro de laboratorio ($\le 1.0$ segundo) a una distancia fija de $5.0 \pm 0.5$ cm del cabezal sensor.
3. **No Ignición:** Prohibida terminantemente la presencia de llamas abiertas, chispas o herramientas no intrínsecamente seguras en la zona de prueba.
4. **Desconexión Rápida:** Disponer de interruptor general accesible para desenergizar el banco de pruebas inmediatamente ante cualquier anomalía.

---

## 4. Subsistema Auxiliar: Gemelo Digital EXPOSIS 2026 (Demostración Pública)

El subsistema ubicado en `exposis_twin/` (servidor WebSocket en puerto `8765`, interfaz 3D en React y simulación para `demo-twin-01`) constituye una **herramienta auxiliar de divulgación visual** diseñada para la feria EXPOSIS 2026.
- Su verificación solo es requerida si se opera el stand de exhibición con pantalla 3D en vivo.
- **Aislamiento experimental:** El estado del gemelo digital no interviene en el bucle crítico de mitigación del nodo embebido ni forma parte del dataset científico `experimental_results.csv`.
