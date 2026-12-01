# Walkthrough: Hotspot del Celular + ESP32 + APK sin Editar Código (Día de la Expo)

Esta guía te explica cómo conectar **tu celular (datos móviles como Hotspot) + tu laptop (Docker / App) + tu ESP32 físico + el APK** en menos de 2 minutos, sin volver a compilar ni reflashear código en el ESP32.

---

## 1. Preparación antes de empezar (en tu celular y laptop)

1. **Enciende el Hotspot de tu celular** (zona Wi-Fi / compartir Internet móvil, idealmente en banda **2.4 GHz** — el ESP32-WROOM-32 solo ve redes 2.4 GHz).
2. **Conecta tu laptop al Wi-Fi de ese Hotspot.**
   *(Si la laptop no tiene Internet o solo usas una red local LAN, igual funciona perfecto entre laptop, ESP32 y celular).*
3. **Asegura Docker encendido en la laptop:**
   - Contenedores activos: `mep_emqx`, `mep_net_proxy`, `mep_decision_service`.
4. **Conecta tu ESP32 por USB (`COM5`) a la laptop.**
5. **Arranca el puente y servidor móvil:**
   - Ejecuta **`LANZAR_APP_Y_TUNEL.bat`** (o `.venv\Scripts\python.exe mobile_app\server.py` si estás solo en LAN sin túnel).
   - Verás en la consola:
     - Tu enlace LAN local (`http://<IP_DE_TU_LAPTOP>:8100`) y
     - Si hay Internet en el hotspot, el enlace HTTPS de Cloudflare (`https://xxxx.trycloudflare.com`).

---

## 2. Conectar el APK a tu ESP32 y configurar su Wi-Fi (sin meter código)

1. Abre tu **APK `MEP GLP-IoT`** en el celular.
2. Ve a la pestaña **Control**:
   - En **Alertas en este celular**:
     - Toca **Activar notificaciones** (acepta el permiso de Android).
     - Toca **Probar sirena** y **Probar aviso** una vez (esto desbloquea el audio de Android para que la sirena suene sola durante la demo).
   - En **Servidor en vivo (ESP32 por USB / Túnel)**:
     - Si el hotspot tiene datos móviles: pega el enlace `https://xxxx.trycloudflare.com` que salió en `LANZAR_APP_Y_TUNEL.bat` y toca **Conectar**.
     - *(Opcional en Chrome Android sin usar Render: también puedes abrir directo `http://<IP_DE_TU_LAPTOP>:8100` como web/PWA instalable).*
     - Verifica que arriba a la derecha aparezca en verde **`ESP32 en vivo`**.
3. Configura el Wi-Fi del ESP32 para ese hotspot (**en la tarjeta `Wi-Fi del ESP32`**):
   - Toca **Escanear redes cercanas** → espera 2–4 segundos → toca el chip con el nombre de tu hotspot (ej. `MiCelular`).
   - Escribe la **Contraseña Wi-Fi** del hotspot.
   - Toca **Usar IP laptop actual** (auto-rellena la IP de la laptop en el hotspot, ej. `192.168.43.x`, para que el ESP32 alcance a `mep_net_proxy:1883`).
   - Toca **Conectar ESP32**.
   - El servidor envía `SET_WIFI` directo por USB serial al ESP32; en ~5–10 s el ESP32 aparece conectado en EMQX (`http://localhost:18083`) y los datos reales ya circulan por **Hotspot + MQTT + Proxy Docker `tc netem`**.

> **Nota si solo usas 1 celular:** En algunos teléfonos Android, cuando activas el Hotspot, las conexiones entre el *propio teléfono hotspot* y un cliente Wi-Fi local (tu laptop) a veces están aisladas para IPs `192.168.x.x` directas, **pero el túnel `https://....trycloudflare.com` sí funciona siempre** porque sale por tus datos móviles. Por eso `LANZAR_APP_Y_TUNEL.bat` es la vía más segura en la expo.

---

## 3. ¿Por qué no usamos un portal `192.168.4.1` (SoftAP) en el ESP32 antes del examen?

- En **un producto comercial terminado** para casa o restaurante, el ESP32 arranca la primera vez creando su propio Wi-Fi (`MEP-GLP-Setup` en `192.168.4.1`, tipo WiFiManager / portal cautivo) donde el dueño ingresa desde el navegador de su celular, guarda el Wi-Fi y la clave en memoria NVS (`Preferences.h`) y luego no necesita USB.
- En **nuestro prototipo de exposición**, el firmware de `esp32-01` está validado exactamente igual que en los 42 ensayos del paper (`pytest` + hardware real). Por eso, en lugar de inyectar un servidor web SoftAP nuevo dentro del ESP32 justo antes de exponer (que podría interferir con `commTask` en Core 0), aprovechamos los comandos **`SCAN_WIFI` y `SET_WIFI` que ya existen en el firmware** (`firmware/src/main.cpp`), controlándolos de forma visual y segura desde la App Móvil por USB.
- **Cómo escalar a producto sin PC:** solo se habilita `Preferences.h` + portal SoftAP `192.168.4.1` en el primer arranque del ESP32 y un broker EMQX TLS alojado en la nube o Raspberry Pi.
