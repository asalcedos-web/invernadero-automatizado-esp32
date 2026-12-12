#ifndef ALGORITMOS_H
#define ALGORITMOS_H

#include <Arduino.h>
#include "config.h"

// Ordenamiento por inserción (Requisito R9)
void ordenarInsercion(int datos[], int n) {
  for (int i = 1; i < n; i++) {
    int clave = datos[i];
    int j = i - 1;
    while (j >= 0 && datos[j] > clave) {
      datos[j + 1] = datos[j];
      j--;
    }
    datos[j + 1] = clave;
  }
}

// Cálculo de mediana para filtrar ruido impulsivo en ADC
int obtenerMediana(const int muestras[], int n) {
  int copia[TAM_VENTANA];
  for (int i = 0; i < n; i++) {
    copia[i] = muestras[i];
  }
  ordenarInsercion(copia, n);
  return copia[n / 2];
}

// Adquisición filtrada y conversión a porcentaje de humedad del suelo
float leerSueloFiltrado() {
  int ventana[TAM_VENTANA];
  for (int i = 0; i < TAM_VENTANA; i++) {
    ventana[i] = analogRead(PIN_SUELO);
  }
  int adcLimpio = obtenerMediana(ventana, TAM_VENTANA);
  float porcentaje = ((float)(ADC_SECO - adcLimpio) / (ADC_SECO - ADC_MOJADO)) * 100.0;
  return constrain(porcentaje, 0.0, 100.0);
}

// Búsqueda de valores mínimo y máximo en historial reciente (Requisito R9)
void obtenerExtremos(const float historial[], int cantidad, float &minVal, float &maxVal) {
  if (cantidad <= 0) {
    minVal = 0.0;
    maxVal = 0.0;
    return;
  }
  minVal = historial[0];
  maxVal = historial[0];
  for (int i = 1; i < cantidad; i++) {
    if (historial[i] < minVal) minVal = historial[i];
    if (historial[i] > maxVal) maxVal = historial[i];
  }
}

#endif
