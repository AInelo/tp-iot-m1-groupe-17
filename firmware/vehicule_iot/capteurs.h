// Lecture des 4 capteurs. Une valeur absente vaut NAN (envoyée « null » : capteur hors service).
#pragma once

struct Mesures {
  float temperatureC;   // DS18B20 ; -127 si la sonde ne répond pas (TEMPERATURE_INVALIDE_C)
  float vibrationG;     // MPU6050 : écart max à 1 g sur la fenêtre, en g
  float pressionPct;    // potentiomètre : 0-100 %
  float batterieV;      // tension des piles (moyenne glissante)
};

void capteursInitialiser();
Mesures capteursLire();   // bloque environ FENETRE_VIBRATION_MS
