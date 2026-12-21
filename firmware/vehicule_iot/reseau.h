// Wi-Fi (plusieurs points d'accès), heure NTP, MQTT sur TLS vers le serveur.
#pragma once
#include <stddef.h>
#include "actions.h"

enum EtatReseau { WIFI_RECHERCHE, WIFI_CONNECTE, SERVEUR_CONNECTE };

void reseauInitialiser();                // à appeler avant de lancer les tâches
void reseauTache(void*);                  // tâche FreeRTOS : connexion et reconnexion, à l'infini
void reseauTacheLed(void*);               // LED bleue : rapide = cherche le Wi-Fi, lente = cherche le serveur, fixe = connecté
EtatReseau reseauEtat();
bool reseauPublierMesure(const char* json, size_t longueur);
void reseauPublierAcquittement(const Acquittement& a);
bool reseauCommandeRecue(CommandeBrute* c, uint32_t attenteMs);   // commandes reçues du serveur
