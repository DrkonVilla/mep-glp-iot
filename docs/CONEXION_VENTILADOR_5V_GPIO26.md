# Guía Exacta de Conexión: Ventilador 5 V DC en `GPIO26` (Circuito Físico y Wokwi `475828234805359617`)

Esta guía te indica paso a paso cómo agregar los **4 componentes nuevos** (ventilador 5 V, transistor NPN, resistencia `1 kΩ` y diodo `1N4007`) **sin tocar nada de lo que ya tienes armado**, usando directamente el pin **`GPIO26`** (`PIN_MITIGATION_FAN = 26`) que ya está programado en el firmware (`firmware/src/main.cpp`).

![Diagrama de conexión del ventilador 5 V en GPIO26](diagrama_conexion_ventilador_5v.png)

---

## 1. Lo que YA tienes conectado (NO lo muevas)

| Componente actual | Pin del ESP32 | Estado en protoboard |
|:--|:--|:--|
| Sensor MQ-2 (`AOUT`) | `GPIO34` (con divisor `10 kΩ / 20 kΩ`) | Ya conectado |
| Sensor MQ-5 (`AOUT`) | `GPIO35` (con divisor `10 kΩ / 20 kΩ`) | Ya conectado |
| LED verde + `220 Ω` | `GPIO25` | Ya conectado |
| LED rojo + `220 Ω` | `GPIO23` | Ya conectado |
| Buzzer activo | `GPIO19` | Ya conectado |
| Alimentación sensores | `VIN / 5V` y `GND` común | Ya conectado |
| **Salida de mitigación** | **`GPIO26`** | **Libre hasta ahora -> Aquí conectas el ventilador** |

> El firmware **no necesita cambios**: cuando hay riesgo `ALERT` ($\Delta \ge 400$ ADC), el ESP32 pone `GPIO26` en `HIGH` (`3.3 V`), y cuando vuelve a `NORMAL` o `WARNING` lo pone en `LOW` (`0 V`).

---

## 2. Esquema rápido de conexiones (5 cables/pasos)

```text
  ESP32 GPIO26 ──[ Resistencia 1 kΩ ]──> Base (B) del Transistor NPN
                                                │
                                         Colector (C) ──┬──── Cable NEGRO (-) del Ventilador 5V
                                                │       │
                                            Emisor (E)  └───|>|─── (Diodo 1N4007, franja gris) ──┐
                                                │       Ánodo (-)                          Cátodo (+)
                                                ▼                                                │
                                         Riel GND común                                   +5 V (VIN o cargador)
                                                                                                 │
                                                         Cable ROJO (+) del Ventilador 5V ───────┘
```

Haz exactamente estas **5 conexiones** en una parte libre de tu protoboard:

1. **Resistencia `1 kΩ` (marrón - negro - rojo) hacia la Base:**
   - Conecta una pata de la resistencia `1 kΩ` al pin **`GPIO26`** del ESP32.
   - Conecta la otra pata de la resistencia `1 kΩ` a la pata **Base (`B`)** del transistor NPN.
2. **Emisor a tierra (`GND`):**
   - Conecta la pata **Emisor (`E`)** del transistor directamente al **riel azul/negro `GND`** común del ESP32.
3. **Colector al cable negativo del ventilador:**
   - Conecta la pata **Colector (`C`)** del transistor al cable **NEGRO (`-`)** del ventilador 5 V.
4. **Cable positivo del ventilador a `+5 V`:**
   - Conecta el cable **ROJO (`+`)** del ventilador al riel **`5 V` (`VIN`)** (lee la nota de alimentación abajo por si el ESP32 se reinicia).
5. **Diodo `1N4007` en paralelo al ventilador (MUY IMPORTANTE la orientación):**
   - El diodo protege el transistor contra picos inversos del motor. Tiene un cuerpo negro y una **franja plateada/gris** en un extremo (cátodo).
   - **Extremo CON franja plateada (`cátodo`):** conectado al cable **ROJO (`+5 V`)** del ventilador.
   - **Extremo SIN franja / todo negro (`ánodo`):** conectado al cable **NEGRO (`-`)** del ventilador (el mismo nodo que el **Colector `C`** del transistor).
   - *Nunca* conectes la franja plateada a `GND` directo o harás un cortocircuito en la fuente de 5 V.

---

## 3. Cuidado con el orden de pines (B-C-E) según tu transistor

Antes de enchufar el USB, revisa qué código dice impreso en el cuerpo plástico negro de tu transistor y míralo **de frente (lado plano o con letras mirando hacia ti)** con las patas apuntando hacia abajo, de **izquierda a derecha**:

| Modelo impreso en el transistor | Encapsulado | Patas de Izquierda -> Derecha |
|:--|:--|:--|
| **`2N2222A` / `PN2222A` / `P2N2222A`** | Plástico pequeño (TO-92) | **`E` (1) — `B` (2) — `C` (3)** |
| **`BC337` / `BC547` / `BC548`** | Plástico pequeño (TO-92) | **`C` (1) — `B` (2) — `E` (3)** *(al revés que el 2N2222A)* |
| **`S8050` / `2N3904`** | Plástico pequeño (TO-92) | **`E` (1) — `B` (2) — `C` (3)** |
| **`TIP122` / `TIP31C`** | Grande con aleta metálica atrás (TO-220) | **`B` (1) — `C` (2) — `E` (3)** |
| **`BD139`** | Mediano plano (TO-126, letras al frente) | **`E` (1) — `C` (2) — `B` (3)** |

---

## 4. Aviso de corriente (Brownout / reinicio del ESP32)

Los dos sensores **MQ-2 y MQ-5** consumen ~150 mA cada uno por su calentador interno (~300 mA en total). Al arrancar, un ventilador de 5 V puede pedir otros 150–250 mA pico.

- **Prueba primero desde `VIN` (5 V del ESP32)** si usas un puerto USB bueno (laptop o cargador 5 V 2 A).
- **Si ves que al encender el ventilador el ESP32 parpadea, se desconecta de Wi-Fi o se reinicia por USB**, usa un cargador viejo de celular (5 V) solo para el ventilador:
  - Cable rojo (`+`) del ventilador -> `+5 V` del cargador externo.
  - Cable negativo (`-`) del cargador externo -> conectado al **mismo riel `GND` de la protoboard del ESP32** (*tierra común obligatoria*).
  - **No juntes** el `+5 V` del cargador con el `VIN` del ESP32.

---

## 5. Prueba rápida en 30 segundos

1. Conecta el ESP32 a la laptop por USB (`COM5`) y verifica que el LED verde (`GPIO25`) esté encendido (estado `NORMAL`).
2. Acerca brevemente gas de un **encendedor sin chispa/sin llama** a cualquiera de los dos sensores (MQ-2 o MQ-5).
3. En cuanto supere $\Delta \ge 400$ ADC (`ALERT`):
   - Se enciende el **LED rojo** (`GPIO23`),
   - Suena el **buzzer** (`GPIO19`), y
   - Se enciende el **ventilador 5 V** (`GPIO26`).
4. Retira el encendedor o sopla aire limpio sobre el sensor (~5 segundos): al bajar por debajo del umbral, el sistema regresa a LED verde y apaga buzzer + ventilador.

*(Nota: En Wokwi no existe un componente estándar de "ventilador 5 V"; en la simulación digital puedes dejar un LED adicional con resistencia o un motor paso/relevador conectado en `GPIO26` únicamente para demostrar la conmutación lógica, mientras que en la protoboard física se conecta el circuito real de arriba).*
