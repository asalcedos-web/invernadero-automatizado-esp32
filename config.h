#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>

// --- Asignación de pines ESP32 DevKit v1 (coherente con Fase 2) ---
const uint8_t PIN_DHT       = 4;   // Sensor DHT22 (1-Wire con pull-up 4.7k)
const uint8_t PIN_SUELO     = 34;  // Sensor capacitivo v1.2 (ADC1)
const uint8_t PIN_BOTON     = 25;  // Pulsador selector Auto/Manual (INPUT_PULLUP)
const uint8_t PIN_LED       = 2;   // LED indicador de estado y alarmas
const uint8_t PIN_SERVO     = 18;  // Servomotor MG996R (PWM 50 Hz)
const uint8_t PIN_VENT      = 19;  // Compuerta MOSFET IRLZ44N ventilador 12V
const uint8_t PIN_BOMBA     = 23;  // Compuerta MOSFET IRLZ44N bomba agua 12V

// --- Parámetros de calibración del sensor de suelo ---
const int ADC_SECO          = 3100; // Lectura ADC en aire seco (0 %)
const int ADC_MOJADO        = 1350; // Lectura ADC sumergido en agua (100 %)

// --- Umbrales de control con histéresis (coherentes con Fase 2) ---
const float TEMP_ON         = 28.0; // Encendido ventilador y apertura ventana (°C)
const float TEMP_OFF        = 25.0; // Apagado ventilador y cierre ventana (°C)
const float TEMP_ALARMA     = 35.0; // Umbral de alarma crítica por sobretemperatura (°C)

const float SUELO_ON        = 30.0; // Encendido de bomba de riego (%)
const float SUELO_OFF       = 60.0; // Apagado de bomba de riego (%)

// --- Ángulos de la ventana cenital ---
const int ANGULO_CERRADO    = 0;
const int ANGULO_MANUAL     = 45;
const int ANGULO_ABIERTO    = 90;

// --- Temporización no bloqueante y seguridad ---
const unsigned long PERIODO_MUESTREO_MS = 1000;  // Envío y control cada 1 s
const unsigned long TIEMPO_ANTIRREBOTE  = 200;   // Filtro de rebotes del botón (ms)
const unsigned long MAX_TIEMPO_RIEGO    = 15000; // Límite continuo de bomba (15 s)
const int TAM_VENTANA                   = 5;     // Ventana del filtro de mediana
const int TAM_HISTORIAL                 = 20;    // Capacidad de historial circular

// --- Estados de la Máquina de Estados Finitos (FSM) ---
enum EstadoSistema {
  NORMAL,
  ENFRIANDO,
  RIEGO,
  MANUAL,
  ALARMA
};

#endif
