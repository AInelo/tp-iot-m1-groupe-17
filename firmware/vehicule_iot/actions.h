// Moteurs (L298N), LED et buzzer. Les commandes réseau passent par actionsCommande(), qui applique
// les mêmes règles que shared/vehicule_commun/limites.py : c'est la dernière barrière de sécurité.
#pragma once
#include <stdint.h>
#include "diagnostic.h"

struct CommandeBrute {
  char id[41];
  char action[12];
  float vitessePct;   // NAN si absente
  float dureeMs;      // NAN si absente
};

struct Acquittement {
  char id[41];
  const char* statut;   // "executee", "ajustee", "refusee"
  char raison[120];
  int pwm[2];
};

void actionsInitialiser();
void actionsTacheMoteurs(void*);                      // tâche FreeRTOS : rampe, durée, pause d'inversion
Acquittement actionsCommande(const CommandeBrute& c, float batterieV);
void actionsArreter(const char* pourquoi);           // arrêt immédiat (panne, perte du serveur)
void actionsSecurite(const Diagnostic& d);           // LED rouge/verte, buzzer, verrou de sécurité
void actionsPwm(int pwm[2]);                         // PWM appliqué (signé, -255..255)
