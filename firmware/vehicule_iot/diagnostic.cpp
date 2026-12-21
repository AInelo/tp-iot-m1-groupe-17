// Diagnostic des pannes : même logique que shared/vehicule_commun/diagnostic.py.
// Gravité : 3 = arrêt immédiat, 2 = alerte (arrêt sous SEUIL_BATTERIE_ARRET_V), 1 = alerte.
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "seuils.h"
#include "diagnostic.h"

const char* const NOMS_PANNES[NB_PANNES] = {"CAPTEUR_HS", "SURCHAUFFE", "VIBRATION", "BATTERIE_FAIBLE", "PRESSION_BASSE"};
static const uint8_t GRAVITE[NB_PANNES] = {3, 3, 3, 2, 1};

Diagnostic diagnostiquer(const Mesures& m) {
  Diagnostic d = {};
  bool arret = false;

  // Capteur hors service : valeur absente, ou sonde de température débranchée (-127)
  const char* capteurHs = nullptr;
  if (isnan(m.temperatureC)) capteurHs = "de température";
  else if (isnan(m.vibrationG)) capteurHs = "de vibration";
  else if (isnan(m.pressionPct)) capteurHs = "de pression";
  else if (isnan(m.batterieV)) capteurHs = "de tension batterie";
  else if (m.temperatureC <= TEMPERATURE_INVALIDE_C) capteurHs = "de température";
  if (capteurHs) {
    d.pannes[CAPTEUR_HS] = true;
    snprintf(d.message, sizeof d.message, MSG_CAPTEUR_HS, capteurHs);
    arret = true;
  }

  if (!isnan(m.temperatureC) && m.temperatureC > SEUIL_TEMPERATURE_MAX_C) d.pannes[SURCHAUFFE] = true;
  if (!isnan(m.vibrationG) && m.vibrationG > SEUIL_VIBRATION_MAX_G) d.pannes[VIBRATION] = true;
  if (!isnan(m.batterieV) && m.batterieV < SEUIL_BATTERIE_ALERTE_V) {
    d.pannes[BATTERIE_FAIBLE] = true;
    if (m.batterieV < SEUIL_BATTERIE_ARRET_V) arret = true;
  }
  if (!isnan(m.pressionPct) && m.pressionPct < SEUIL_PRESSION_MIN_PCT) d.pannes[PRESSION_BASSE] = true;

  uint8_t graviteMax = 0;
  for (int i = 0; i < NB_PANNES; i++)
    if (d.pannes[i] && GRAVITE[i] > graviteMax) graviteMax = GRAVITE[i];
  if (graviteMax == 3) arret = true;

  if (!capteurHs) {
    static const char* const MESSAGES[NB_PANNES] = {"", MSG_SURCHAUFFE, MSG_VIBRATION, MSG_BATTERIE, MSG_PRESSION_BASSE};
    for (int i = 0; i < NB_PANNES; i++)
      if (d.pannes[i]) { strncpy(d.message, MESSAGES[i], sizeof d.message - 1); break; }
  }

  d.etat = graviteMax == 0 ? "OK" : (graviteMax == 3 || arret ? "PANNE" : "ALERTE");
  d.moteursActifs = !arret;
  return d;
}
