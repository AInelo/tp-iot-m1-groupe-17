// GÉNÉRÉ par firmware/tools/generer_seuils_h.py depuis shared/seuils.json : NE PAS ÉDITER À LA MAIN.
#pragma once

#define PERIODE_ENVOI_MS        5000
#define SEUIL_TEMPERATURE_MAX_C 60.0f
#define TEMPERATURE_INVALIDE_C  -127.0f
#define SEUIL_VIBRATION_MAX_G   1.5f
#define SEUIL_PRESSION_MIN_PCT  30.0f
#define SEUIL_BATTERIE_ALERTE_V 7.0f
#define SEUIL_BATTERIE_ARRET_V  6.6f

#define MSG_SURCHAUFFE     "Moteur trop chaud : arrêter, laisser refroidir 10 min, vérifier que rien ne bloque les roues."
#define MSG_VIBRATION      "Vibrations fortes : resserrer les vis des roues et du support moteur."
#define MSG_PRESSION_BASSE "Pression basse : chercher la fuite, regonfler."
#define MSG_BATTERIE       "Batterie faible : remplacer les piles avant de repartir."
#define MSG_CAPTEUR_HS     "Capteur %s ne répond pas : vérifier son câblage."  // printf : nom du capteur
