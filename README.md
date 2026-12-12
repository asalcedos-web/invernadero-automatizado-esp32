# invernadero-automatizado-esp32

Sistema embebido de monitoreo y control ambiental para un invernadero automatizado basado en **ESP32 DevKit v1** (C++ / Arduino Framework) con máquina de estados finitos (FSM) no bloqueante, etapas de potencia MOSFET con protección inductiva y telemetría serial en tiempo real en **Python 3** (`pyserial`, `tkinter` y `matplotlib`).

**Autor:** Alexander Suarez Salcedo  
**Asignatura:** Algorítmica y Programación II – Ingeniería Electrónica  
**Institución:** Universidad INCCA de Colombia  

---

## 1. Arquitectura del Sistema

El sistema implementa el ciclo **medir → decidir → actuar → visualizar** organizado en cuatro capas funcionales:

1. **Percepción:** Adquisición de temperatura y humedad relativa del aire mediante sensor digital **DHT22** y medición analógica de humedad del sustrato mediante **sensor capacitivo v1.2** (ADC de 12 bits), además de un pulsador selector de modo con resistencia *pull-up* interna.
2. **Procesamiento:** Ejecución no bloqueante (`millis()`) en el **ESP32 DevKit v1**, filtrado digital mediante ventana de mediana (ordenamiento por inserción, $n = 5$), búsqueda de extremos en búfer circular y lógica de control mediante Máquina de Estados Finitos (`NORMAL`, `ENFRIANDO`, `RIEGO`, `MANUAL`, `ALARMA`) con márgenes de histéresis.
3. **Actuación:** Conmutación de cargas de **12 V DC** (ventilador extractor y bomba de agua sumergible) mediante transistores MOSFET canal N de nivel lógico (**IRLZ44N**) con diodos de rueda libre (**1N4007**), apertura/cierre de ventana cenital (`0°` a `90°`) con servomotor **MG996R** por PWM de 50 Hz y LED local de señalización.
4. **Visualización:** Transmisión periódica cada `1000 ms` a `115200 baudios` de la trama `$DAT` hacia una interfaz gráfica de escritorio en Python (`monitor_invernadero.py`) con tarjetas numéricas, indicadores de actuadores, alertas visuales, gráficas de tendencia en tiempo real y exportación histórica a `.csv`.

---

## 2. Asignación de Pines y Conexiones (ESP32 DevKit v1)

| Dispositivo / Señal | Pin ESP32 | Tipo de Señal | Detalle de Conexión y Protección |
| :--- | :--- | :--- | :--- |
| Sensor DHT22 (Temp. y Hum. Aire) | `GPIO 4` | Digital (1-Wire) | Alimentación 3,3 V y resistencia *pull-up* externa de 4,7 kΩ en DATA. |
| Sensor Humedad de Suelo v1.2 | `GPIO 34` | Entrada Analógica (ADC1) | Salida analógica 0–3,3 V (`3100` en seco = 0 %, `1350` en agua = 100 %). |
| Pulsador Selector Auto/Manual | `GPIO 25` | Entrada Digital | Configurado con `INPUT_PULLUP` interno y antirrebote de 200 ms. |
| LED Indicador de Estado / Alarma | `GPIO 2` | Salida Digital | LED rojo de 5 mm con resistencia limitadora de 220 Ω a GND. |
| Servomotor MG996R (Ventana) | `GPIO 18` | Salida PWM (50 Hz) | Alimentación externa de 5 V con condensador de desacople de 1000 µF y GND común. |
| MOSFET Ventilador Extractor 12 V | `GPIO 19` | Salida Digital | IRLZ44N con resistencia de compuerta de 220 Ω, *pull-down* de 10 kΩ y diodo 1N4007. |
| MOSFET Bomba de Agua 12 V | `GPIO 23` | Salida Digital | IRLZ44N con resistencia de compuerta de 220 Ω, *pull-down* de 10 kΩ y diodo 1N4007. |

---

## 3. Reglas de Control e Histéresis

* **Ventilación y ventana cenital:** Se activa (`Ventilador = ON`, `Servo = 90°`) cuando `TempAire >= 28,0 °C` y se desactiva (`Ventilador = OFF`, `Servo = 0°`) cuando `TempAire <= 25,0 °C`.
* **Riego automático:** Se activa (`Bomba = ON`) cuando `HumSuelo <= 30,0 %` y se detiene cuando `HumSuelo >= 60,0 %` o al alcanzar el límite continuo de seguridad de `15 s`.
* **Alarma crítica:** Se dispara (`Estado = ALARMA`, LED encendido) si `TempAire >= 35,0 °C` o ante falla de lectura del sensor DHT22 (`-1.0`).

---

## 4. Estructura del Repositorio

```text
invernadero-automatizado-esp32/
├── config.h                                                   # Pines, constantes de calibración, umbrales y estados FSM
├── algoritmos.h                                               # Filtro de mediana (inserción), lectura ADC y extremos
├── main.ino                                                   # Lazo principal no bloqueante, FSM y trama serial $DAT
├── monitor_invernadero.py                                     # Interfaz gráfica en Python (Tkinter + Matplotlib + CSV)
├── entregable 1 de proyecto algoritmica.pdf                   # Fase 1: Formulación y planteamiento del problema
├── fase 2 algoridmica y programacion.pdf                      # Fase 2: Diseño conceptual, cálculos y esquemático
├── Fase 3. Implementación por etapas en el microcontrolador.pdf # Fase 3: Desarrollo incremental del firmware (E1–E6)
├── Fase 4. Visualización de datos e integración.pdf           # Fase 4: Interfaz gráfica e integración serial
├── Fase 5. Pruebas, validación y ajuste.pdf                   # Fase 5: Pruebas unitarias, calibración y matriz R1–R10
└── README.md                                                  # Documentación general del repositorio
