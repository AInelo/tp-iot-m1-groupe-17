// Modèle : copier en secrets.h (ignoré par Git, dépôt public) puis remplir.
//   cp secrets.example.h secrets.h
#pragma once

struct ReseauWifi {
  const char* ssid;
  const char* motDePasse;
};

// Points d'accès essayés au démarrage : le plus fort signal parmi ceux présents est choisi.
static const ReseauWifi RESEAUX_WIFI[] = {
  {"NOM_DU_RESEAU_1", "mot-de-passe-1"},
  {"NOM_DU_RESEAU_2", "mot-de-passe-2"},
};

// Mot de passe MQTT du robot : MQTT_MOT_DE_PASSE_ROBOT dans le .env.prod (racine du dépôt).
#define MQTT_MOT_DE_PASSE "A_REMPLIR_DEPUIS_ENV_PROD"
