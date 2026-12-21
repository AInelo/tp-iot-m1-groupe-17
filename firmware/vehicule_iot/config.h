// Réglages du véhicule : identité, serveur, broches, tâches.
// Les seuils et limites viennent de seuils.h / limites.h (générés depuis shared/, ne pas les copier ici).
#pragma once

// ---------- Identité et serveur ----------
#define DEVICE_ID      "robot-17"                               // = identifiant MQTT (ACL : vehicule/robot-17/#)
#define MQTT_HOTE      "backend-tp-iot-groupe.totonlionel.com"
#define MQTT_PORT      8883                                     // TLS obligatoire
#define MQTT_KEEPALIVE_S 15                                     // le serveur voit la coupure en ~20 s (testament)
#define NTP_1          "pool.ntp.org"
#define NTP_2          "time.google.com"

// ---------- Mode capteurs ----------
// 0 = vrais capteurs. 1 = valeurs simulées (carte seule sur le bureau, sans capteurs ni piles).
// Peut être forcé à la compilation : --build-property "compiler.cpp.extra_flags=-DCAPTEURS_SIMULES=1"
#ifndef CAPTEURS_SIMULES
#define CAPTEURS_SIMULES 0
#endif

// ---------- Broches (code de base de Caleb, arduino/code_base_ESP32_BenNevis_J1.ino) ----------
#define PIN_DS18B20    4      // + 4,7 kΩ entre data et 3,3 V
#define PIN_SDA        21     // MPU6050
#define PIN_SCL        22
#define PIN_PRESSION   34     // potentiomètre 0-3,3 V = 0-100 %
#define PIN_BATTERIE   35     // pont diviseur 30k/10k (FACTEUR_PONT_DIVISEUR dans limites.h)
#define PIN_BUZZER     18
#define PIN_LED_ROUGE  19
#define PIN_LED_VERTE  23
#define PIN_LED_STATUT 2      // LED bleue intégrée : état du réseau
// L298N : moteur A = côté gauche, moteur B = côté droit
#define PIN_ENA        25
#define PIN_IN1        26
#define PIN_IN2        27
#define PIN_ENB        33
#define PIN_IN3        14
#define PIN_IN4        12     // broche de démarrage : ne rien y brancher qui la tire à 3,3 V au boot

#define PWM_FREQUENCE_HZ  1000
#define PWM_RESOLUTION    8   // 0..255, comme PWM_MAX

// ---------- Tâches FreeRTOS (cœur 0 = réseau, cœur 1 = temps réel du véhicule) ----------
#define PERIODE_MOTEURS_MS     20     // rampe et fin de commande
#define FENETRE_VIBRATION_MS   200    // échantillonnage du MPU6050 avant chaque envoi
#define TAILLE_FILE_COMMANDES  8
