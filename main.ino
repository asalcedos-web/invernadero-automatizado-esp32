#include <Arduino.h>
#include <DHT.h>
#include <ESP32Servo.h>
#include "config.h"
#include "algoritmos.h"

#define TIPO_DHT DHT22

DHT dht(PIN_DHT, TIPO_DHT);
Servo ventanaServo;

// Variables globales de estado y temporización
EstadoSistema estadoActual = NORMAL;
bool modoManual = false;
bool estadoVent = false;
bool estadoBomba = false;
int anguloActual = ANGULO_CERRADO;

unsigned long tAnteriorMuestreo = 0;
unsigned long tInicioRiego = 0;
unsigned long tUltimoBoton = 0;

// Búfer circular para historial de temperatura
float historialTemp[TAM_HISTORIAL];
int indiceHist = 0;
int totalHist = 0;

void registrarHistorial(float temp) {
  historialTemp[indiceHist] = temp;
  indiceHist = (indiceHist + 1) % TAM_HISTORIAL;
  if (totalHist < TAM_HISTORIAL) totalHist++;
}

void atenderSelectorModo() {
  if (digitalRead(PIN_BOTON) == LOW) {
    unsigned long ahora = millis();
    if (ahora - tUltimoBoton >= TIEMPO_ANTIRREBOTE) {
      tUltimoBoton = ahora;
      modoManual = !modoManual;
      estadoActual = modoManual ? MANUAL : NORMAL;
    }
  }
}

void actualizarLogicaFSM(float temp, float humSuelo, bool falloSensor) {
  if (falloSensor || temp >= TEMP_ALARMA) {
    estadoActual = ALARMA;
    return;
  }

  if (modoManual) {
    estadoActual = MANUAL;
    return;
  }

  switch (estadoActual) {
    case NORMAL:
      if (temp >= TEMP_ON) {
        estadoActual = ENFRIANDO;
      } else if (humSuelo <= SUELO_ON) {
        estadoActual = RIEGO;
        tInicioRiego = millis();
      }
      break;

    case ENFRIANDO:
      if (temp <= TEMP_OFF) {
        estadoActual = NORMAL;
      }
      break;

    case RIEGO:
      if (humSuelo >= SUELO_OFF || (millis() - tInicioRiego >= MAX_TIEMPO_RIEGO)) {
        estadoActual = NORMAL;
      }
      break;

    case ALARMA:
      if (!falloSensor && temp <= (TEMP_ALARMA - 2.0)) {
        estadoActual = NORMAL;
      }
      break;

    case MANUAL:
      if (!modoManual) estadoActual = NORMAL;
      break;
  }
}

void aplicarSalidas() {
  switch (estadoActual) {
    case NORMAL:
      estadoVent = false;
      estadoBomba = false;
      anguloActual = ANGULO_CERRADO;
      digitalWrite(PIN_LED, LOW);
      break;

    case ENFRIANDO:
      estadoVent = true;
      estadoBomba = false;
      anguloActual = ANGULO_ABIERTO;
      digitalWrite(PIN_LED, LOW);
      break;

    case RIEGO:
      estadoVent = false;
      estadoBomba = true;
      anguloActual = ANGULO_CERRADO;
      digitalWrite(PIN_LED, LOW);
      break;

    case MANUAL:
      estadoVent = true;
      estadoBomba = false;
      anguloActual = ANGULO_MANUAL;
      digitalWrite(PIN_LED, HIGH);
      break;

    case ALARMA:
      estadoVent = true;
      estadoBomba = false;
      anguloActual = ANGULO_ABIERTO;
      digitalWrite(PIN_LED, HIGH);
      break;
  }

  digitalWrite(PIN_VENT, estadoVent ? HIGH : LOW);
  digitalWrite(PIN_BOMBA, estadoBomba ? HIGH : LOW);
  ventanaServo.write(anguloActual);
}

void enviarTramaSerial(float temp, float humAire, float humSuelo) {
  // Formato: $DAT,Tiempo,TempAire,HumAire,HumSuelo,AnguloServo,Ventilador,Bomba,Modo
  Serial.print("$DAT,");
  Serial.print(millis());
  Serial.print(",");
  Serial.print(temp, 1);
  Serial.print(",");
  Serial.print(humAire, 1);
  Serial.print(",");
  Serial.print(humSuelo, 1);
  Serial.print(",");
  Serial.print(anguloActual);
  Serial.print(",");
  Serial.print(estadoVent ? 1 : 0);
  Serial.print(",");
  Serial.print(estadoBomba ? 1 : 0);
  Serial.print(",");
  Serial.println(modoManual ? 'M' : 'A');
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_VENT, OUTPUT);
  pinMode(PIN_BOMBA, OUTPUT);

  digitalWrite(PIN_LED, LOW);
  digitalWrite(PIN_VENT, LOW);
  digitalWrite(PIN_BOMBA, LOW);

  dht.begin();
  ventanaServo.setPeriodHertz(50);
  ventanaServo.attach(PIN_SERVO, 500, 2400);
  ventanaServo.write(ANGULO_CERRADO);
}

void loop() {
  atenderSelectorModo();

  unsigned long ahora = millis();
  if (ahora - tAnteriorMuestreo >= PERIODO_MUESTREO_MS) {
    tAnteriorMuestreo = ahora;

    float temp = dht.readTemperature();
    float humAire = dht.readHumidity();
    float humSuelo = leerSueloFiltrado();

    bool falloSensor = isnan(temp) || isnan(humAire) || temp < -10.0 || temp > 60.0;
    if (!falloSensor) {
      registrarHistorial(temp);
    } else {
      temp = -1.0;
      humAire = -1.0;
    }

    actualizarLogicaFSM(temp, humSuelo, falloSensor);
    aplicarSalidas();
    enviarTramaSerial(temp, humAire, humSuelo);
  }
}
