# MEP GLP IoT — Pre-Piloto

Producto Experimental Mínimo para comparar:

- **A1 — Centralizada mediada por broker:** ESP32 → MQTT/EMQX → servicio central → MQTT → ESP32.
- **A2 — Edge-autónoma:** ESP32 decide y actúa localmente; MQTT queda para supervisión/configuración.

El proyecto está preparado para **Windows 11 + Docker Desktop (WSL2) + ESP32-WROOM-32**. Los umbrales `Δraw = 150/400` son **provisionales pre-piloto** y no representan ppm.

## Hardware actual

| Señal | GPIO |
|---|---:|
| MQ-2 | 34 |
| MQ-5 | 35 |
| LED verde | 25 |
| LED rojo | 23 |
| Buzzer activo | 19 |
| STIMULUS_SYNC | 27 |
| Mitigación lógica / futuro ventilador | 26 |
| Feedback futuro de actuador | 32 |

Mientras no exista ventilador, `I4_gpio_mitigation` es evaluable y `I4_physical_mitigation` permanece `NA`.

## 1. Preparar Python en Windows

PowerShell, desde la raíz del proyecto:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r host\requirements.txt pytest
```

## 2. Levantar EMQX + proxy de degradación + backend A1

Con Docker Desktop abierto:

```powershell
docker compose -f docker\docker-compose.yml up -d --build
docker compose -f docker\docker-compose.yml ps
python docker\scripts\smoke_test.py --path both
```

Puertos:

- `1883`: **única ruta MQTT del ESP32**, pasando por `mep_net_proxy`.
- `1884`: acceso directo del host a EMQX para control/diagnóstico.
- `18083`: dashboard de EMQX.

El ESP32 nunca debe usar `1884` durante B1/B2/B3.

## 3. Configurar el ESP32 sin guardar secretos en Git

Copia:

```powershell
Copy-Item firmware\include\mep_config.example.h firmware\include\mep_config_local.h
```

Edita únicamente `mep_config_local.h`:

```cpp
#define MEP_WIFI_SSID "TU_WIFI"
#define MEP_WIFI_PASSWORD "TU_CLAVE"
#define MEP_MQTT_HOST "IP_DE_TU_PC_WINDOWS"
#define MEP_DEVICE_ID "esp32-01"
```

`MEP_MQTT_HOST` debe ser la IP LAN de Windows alcanzable desde el ESP32, no `127.0.0.1` ni la IP interna de un contenedor.

Si Windows Firewall pregunta, permite Docker/puerto TCP 1883 en la red privada usada para el experimento.

## 4. Compilar y cargar firmware

Con PlatformIO instalado:

```powershell
pio run -d firmware -e esp32dev
pio run -d firmware -e esp32dev -t upload --upload-port COMx
pio device monitor -b 115200
```

El firmware usa una librería MQTT capaz de publicar QoS 1 para mantener el contrato experimental de `command/ack/status`.

## 5. Pruebas automáticas sin liberar GLP

```powershell
pytest host\tests docker\tests firmware\tests_static integration\tests scripts\tests -q
```

Los escenarios sintéticos cubren paridad A1/A2, caída B3, recuperación S5, anomalías S6 y comando inseguro S7. Estas pruebas **no son resultados experimentales físicos**.

## 6. Condiciones de red

### B1 — normal

```powershell
python -c "from host.network_control import NetworkController; NetworkController().set_b1_normal()"
```

### B2 — degradada, solo valor preliminar de ingeniería

Ejemplo para comprobar el mecanismo, no para congelar el paper:

```powershell
python -c "from host.network_control import NetworkController; NetworkController().set_b2_degraded(200,50,10)"
```

Ver qdisc:

```powershell
python -c "from host.network_control import NetworkController; print(NetworkController().inspect_qdisc())"
```

La condición B2 **no se considera validada** hasta medir RTT/entrega realmente observados por el ESP32 mediante el preflight.

### B3 — interrupción total del camino del ESP32

```powershell
python -c "from host.network_control import NetworkController; NetworkController().set_b3_offline()"
```

Restaurar:

```powershell
python -c "from host.network_control import NetworkController; NetworkController().restore_proxy(); NetworkController().set_b1_normal()"
```

## 7. Probe B2 con el ESP32 conectado

Con el nodo en línea y apuntando al puerto `1883`:

```powershell
python -c "from integration.network_probe import run_mqtt_probe; print(run_mqtt_probe('IP_DE_TU_PC_WINDOWS',1883,'esp32-01'))"
```

El probe usa `PING_RTT`/ACK fuera de la ventana del trial, por lo que no contamina I1/I2.

## 8. Auditoría de preparación

```powershell
python scripts\prepilot_audit.py
```

El reporte queda en `docs/PREPILOT_READINESS.md` y diferencia:

- `PASS`
- `BLOCKED_BY_HARDWARE`
- `FAIL`

Un criterio bloqueado nunca se convierte en PASS por asumir que “debería funcionar”.

## 9. Estado científico del MEP

Antes del piloto formal todavía deben obtenerse en el host real:

1. compilación/carga PlatformIO sobre el ESP32;
2. evidencia EMQX de telemetry/status/command/ack;
3. B1/B3 reproducibles con el nodo físico;
4. B2 verificado por RTT/entrega observados;
5. mecanismo solidario para `STIMULUS_SYNC` antes de usar I2 como medición física definitiva;
6. ventilador + relé/MOSFET para pasar de mitigación lógica a mitigación física.

Después se ejecutan los **8–10 pares piloto** para fijar `k`, ventana basal, B2 oficial, `Tmax`, SESOI y el tamaño muestral definitivo.

## Seguridad y alcance

Este repositorio **no automatiza liberación de GLP**. El desarrollo y los dry-runs deben hacerse primero con entradas sintéticas o señales de banco seguras. No se reportan concentraciones en ppm sin calibración gasométrica independiente.
