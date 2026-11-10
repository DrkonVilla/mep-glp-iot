# 📖 Manual de Portabilidad, Redes Wi-Fi y Demostración en Vivo
**Proyecto:** MEP GLP-IoT (Sistema Ciberfísico de Mitigación de Fugas de GLP)

---

## 🌐 1. ¿Cómo conectar el ESP32 a otra red Wi-Fi?

Para cambiar los datos de red que utiliza el ESP32, solo debes editar un archivo y volver a flashear con un solo clic:

1. Abre el archivo:
   👉 `firmware/include/mep_config_local.h`
2. Configura los parámetros según tu red:
   ```c
   #pragma once

   #define MEP_WIFI_SSID "NombreDeTuRed"
   #define MEP_WIFI_PASSWORD "ClaveDeTuRed"
   #define MEP_MQTT_HOST "IP_DE_TU_LAPTOP"     // IP local donde corre la app (ej. 192.168.1.50)
   #define MEP_DEVICE_ID "esp32-01"
   ```
   > 💡 **Para saber la IP de tu laptop:** Abre PowerShell o CMD y escribe `ipconfig`. Busca la línea que dice *IPv4*.
3. Guarda el archivo, conecta el ESP32 por USB y haz doble clic en:
   👉 **`SUBIR_FIRMWARE_ESP32.bat`**
   *(El script compila y sube el nuevo código al ESP32 automáticamente).*

---

## ❓ 2. ¿Qué pasa si la red es PÚBLICA y no tiene contraseña?

El firmware soporta **redes abiertas sin contraseña**. Solo debes dejar la contraseña como comillas vacías `""`:

```c
#define MEP_WIFI_SSID "RedAbierta"
#define MEP_WIFI_PASSWORD ""              // <-- Dejar vacío entre comillas
#define MEP_MQTT_HOST "192.168.X.X"
#define MEP_DEVICE_ID "esp32-01"
```
El ESP32 detectará que no hay contraseña y se autenticará en modo abierto (`OPEN_AUTH`).

### ⚠️ Caso Especial: Redes con «Portal Cautivo» (Universidad, Centros Comerciales, Starbucks)
Si la red pública abre una página web en el navegador exigiendo presionar un botón *"Aceptar términos"* o introducir un correo:
* **Ningún microcontrolador ESP32 puede navegar páginas web para iniciar sesión en portales cautivos.**
* **Solución profesional en 2 segundos:**
  * **Opción A (El truco del Hotspot):** Comparte datos desde tu celular (Zona Wi-Fi portátil) y conecta tanto la laptop como el ESP32 al Hotspot.
  * **Opción B (Modo USB Directo):** Conecta el ESP32 por cable a la laptop. La App Móvil leerá la telemetría a 10 Hz por USB Serie sin requerir Wi-Fi ni internet.

---

## 📱 3. El Truco Maestro: «Zona Wi-Fi Móvil» (Sin tocar código)

Si no quieres cambiar código ni recompilar cada vez que vas a la universidad o a la casa de tu compañero:
1. Activa la **Zona Wi-Fi portátil (Hotspot)** en tu teléfono celular.
2. Asígnale el nombre y contraseña que el ESP32 ya tiene grabados por defecto:
   * **Nombre (SSID):** `Aida`
   * **Contraseña:** `ChoLacho2020`
3. Conecta tu laptop a la red del celular.
4. ¡El ESP32 se conectará al celular al instante en cualquier lugar donde estés!

---

## 💻 4. Procedimiento para Iniciar el Proyecto en OTRA Laptop

Si vas a presentar desde la laptop de un compañero o docente:

### Requisito previo en la otra laptop:
Tener instalado **Python 3.10 o superior** (marcando la casilla ☑️ *"Add python.exe to PATH"*).

### Pasos en Windows:
1. **Descargar el proyecto:**
   ```bash
   git clone https://github.com/DrkonVilla/mep-glp-iot.git
   ```
2. **Iniciar la aplicación:**
   Doble clic en: 👉 **`INICIAR_APP_MOVIL.bat`**
3. **Abrir en el navegador:**
   Ingresa a: `http://localhost:8100`

---

### 🍎 Pasos en Mac (macOS / Linux):
En Mac no se usan archivos `.bat` (Windows), sino los scripts `.sh` incluidos:

1. **Abrir la Terminal de Mac** y clonar el repo:
   ```bash
   git clone https://github.com/DrkonVilla/mep-glp-iot.git
   cd mep-glp-iot
   ```
2. **Dar permisos e iniciar la aplicación:**
   ```bash
   chmod +x *.sh
   ./iniciar_app_movil.sh
   ```
   *(La primera vez crea el entorno virtual `.venv` e instala las librerías automáticamente).*
3. **Abrir en Safari o Chrome:**
   Ingresa a: `http://localhost:8100`
4. **Si quieren subir el firmware al ESP32 desde Mac:**
   ```bash
   ./subir_firmware_esp32.sh
   ```
   *Mac detecta el puerto automáticamente (ej. `/dev/cu.usbserial-0001` o `/dev/cu.SLAB_USBtoUART`).*

---

## 🔌 5. ¿Qué pasa según cómo conectes el hardware en la otra PC?

| Situación | Comportamiento del Sistema |
| :--- | :--- |
| **Conectan el ESP32 por USB** | La app detecta el puerto serie automáticamente (`COM3`, `COM4`, `COM5`, etc.) y opera en **Modo Físico en Vivo** a 10 Hz. |
| **NO tienen el ESP32 a la mano** | La app detecta que no hay puerto serie y activa el **Modo Replay Físico Capturado**. Reproduce la telemetría real de los 36 ensayos para poder exponer y practicar sin hardware. |
| **Quieren reprogramar el ESP32** | Doble clic en **`SUBIR_FIRMWARE_ESP32.bat`**. Detecta el puerto y flashea el firmware sin usar programas externos. |

---

## 📲 6. ¿Cómo abrir la App en el celular durante la exposición?

1. Conecta la laptop y el celular a la **misma red Wi-Fi** (o a la Zona Wi-Fi del celular).
2. En la consola negra de `INICIAR_APP_MOVIL.bat` verás una línea con la IP de la laptop, por ejemplo:
   `http://192.168.1.35:8100`
3. Escribe esa dirección en el navegador de tu celular (Chrome o Safari).
4. La App se abrirá adaptada a pantalla táctil, permitiendo accionar las alertas y ver las gráficas desde el teléfono en vivo.
