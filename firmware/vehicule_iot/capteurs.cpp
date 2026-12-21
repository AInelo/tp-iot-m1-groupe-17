// Lecture des 4 capteurs (d'après le code de base de Caleb, unités alignées sur shared/).
#include <Arduino.h>
#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <math.h>

#include "config.h"
#include "limites.h"
#include "seuils.h"
#include "capteurs.h"

static OneWire oneWire(PIN_DS18B20);
static DallasTemperature sonde(&oneWire);
static Adafruit_MPU6050 mpu;
static bool mpuPresent = false;
static float batterieMoyenne = NAN;

void capteursInitialiser() {
  analogReadResolution(12);
#if CAPTEURS_SIMULES
  Serial.println("[capteurs] MODE SIMULÉ : valeurs générées, aucun capteur lu");
#else
  sonde.begin();
  sonde.setWaitForConversion(true);
  Wire.begin(PIN_SDA, PIN_SCL);
  mpuPresent = mpu.begin();
  if (mpuPresent) {
    mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
    mpu.setFilterBandwidth(MPU6050_BAND_44_HZ);
  }
  Serial.printf("[capteurs] DS18B20 : %d sonde(s), MPU6050 : %s\n", sonde.getDeviceCount(),
                mpuPresent ? "présent" : "ABSENT (vérifier SDA 21 / SCL 22)");
#endif
}

#if CAPTEURS_SIMULES
Mesures capteursLire() {
  vTaskDelay(pdMS_TO_TICKS(FENETRE_VIBRATION_MS));
  return {30.0f + random(-5, 6) / 10.0f, random(0, 8) / 100.0f, 70.0f + random(-10, 11) / 10.0f,
          9.3f + random(-3, 4) / 100.0f};
}
#else

static float lireTemperature() {
  sonde.requestTemperatures();
  float t = sonde.getTempCByIndex(0);
  return t <= DEVICE_DISCONNECTED_C ? TEMPERATURE_INVALIDE_C : t;
}

static float lireVibration() {
  if (!mpuPresent) return NAN;
  float ecartMax = 0;
  uint32_t fin = millis() + FENETRE_VIBRATION_MS;
  while ((int32_t)(millis() - fin) < 0) {
    sensors_event_t a, g, t;
    if (!mpu.getEvent(&a, &g, &t)) return NAN;
    float norme = sqrtf(a.acceleration.x * a.acceleration.x + a.acceleration.y * a.acceleration.y +
                        a.acceleration.z * a.acceleration.z);
    float ecart = fabsf(norme - SENSORS_GRAVITY_STANDARD) / SENSORS_GRAVITY_STANDARD;  // en g
    if (ecart > ecartMax) ecartMax = ecart;
    vTaskDelay(pdMS_TO_TICKS(5));
  }
  return ecartMax;
}

static float lirePression() {
  uint32_t mv = 0;
  for (int i = 0; i < 8; i++) mv += analogReadMilliVolts(PIN_PRESSION);
  float pct = (mv / 8.0f) / 3300.0f * 100.0f;
  return pct > 100.0f ? 100.0f : pct;
}

static float lireBatterie() {
  uint32_t mv = 0;
  for (int i = 0; i < 16; i++) mv += analogReadMilliVolts(PIN_BATTERIE);
  float v = (mv / 16.0f) / 1000.0f * FACTEUR_PONT_DIVISEUR;
  if (v < 1.0f) return NAN;  // pont non branché ou piles retirées : capteur hors service, pas « batterie vide »
  // moyenne glissante sur ~BAT_MOYENNE_MS : les pointes de démarrage des moteurs ne déclenchent pas d'alerte
  float alpha = (float)PERIODE_ENVOI_MS / (PERIODE_ENVOI_MS + BAT_MOYENNE_MS);
  batterieMoyenne = isnan(batterieMoyenne) ? v : batterieMoyenne + alpha * (v - batterieMoyenne);
  return batterieMoyenne;
}

Mesures capteursLire() {
  Mesures m;
  m.vibrationG = lireVibration();
  m.temperatureC = lireTemperature();
  m.pressionPct = lirePression();
  m.batterieV = lireBatterie();
  return m;
}
#endif
