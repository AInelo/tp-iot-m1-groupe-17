// Diagnostic des pannes : même logique que shared/vehicule_commun/diagnostic.py (fonction pure).
#pragma once
#include <stdint.h>
#include "capteurs.h"

enum CodePanne : uint8_t { CAPTEUR_HS, SURCHAUFFE, VIBRATION, BATTERIE_FAIBLE, PRESSION_BASSE, NB_PANNES };

struct Diagnostic {
  const char* etat;            // "OK", "ALERTE", "PANNE"
  bool pannes[NB_PANNES];      // dans l'ordre de gravité décroissante (= ordre de l'enum)
  char message[200];           // message de réparation de la panne la plus grave
  bool moteursActifs;
};

extern const char* const NOMS_PANNES[NB_PANNES];
Diagnostic diagnostiquer(const Mesures& m);
