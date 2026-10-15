# MEP GLP Docker stack

## Puertos

- `1883`: ruta física del ESP32 -> `mep_net_proxy` -> EMQX. Es la única ruta que debe usar el ESP32.
- `1884`: acceso directo del host/orquestador a EMQX; no usar en el ESP32.
- `18083`: dashboard de EMQX.

## Levantar el stack en Windows 11 + Docker Desktop

Desde la raíz del proyecto:

```powershell
docker compose -f docker/docker-compose.yml up -d --build
docker compose -f docker/docker-compose.yml ps
python docker/scripts/smoke_test.py --path both
```

## Condiciones de red

El controlador Python `host/network_control.py` descubre la interfaz de salida del proxy antes de aplicar `tc netem`.

- B1: elimina el qdisc de degradación.
- B2: aplica latencia, jitter y pérdida provisionales.
- B3: pausa `mep_net_proxy`; la ruta directa `1884` debe continuar operativa.

Los parámetros B2 no son datos científicos hasta que el preflight MQTT mida RTT/pérdida observados sobre la ruta real del ESP32.

## Recuperación

Tras B3, reanudar el proxy y volver a B1 antes del siguiente trial. El qdisc debe inspeccionarse/reaplicarse porque el estado puede cambiar tras reinicios de contenedor.
