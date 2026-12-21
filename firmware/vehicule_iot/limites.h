// GÉNÉRÉ par firmware/tools/generer_seuils_h.py depuis shared/limites.json : NE PAS ÉDITER À LA MAIN.
#pragma once

// Alimentation (6 piles AA)
#define BAT_TENSION_MAX_V      9.9f
#define BAT_MOYENNE_MS         1500
#define FACTEUR_PONT_DIVISEUR  4.0f  // V_batterie = V_adc x facteur

// Moteurs : PWM_AUTORISE(v) plafonne la tension moteur à MOTEUR_TENSION_MAX_V
#define MOTEUR_TENSION_MAX_V   6.0f
#define CHUTE_L298N_V          2.0f
#define PWM_MAX                255
#define PWM_MIN_DEMARRAGE      90
#define RAMPE_PWM_PAR_S        400
#define PAUSE_INVERSION_MS     250

// Commandes reçues par le réseau
#define VITESSE_MAX_PCT        100
#define DUREE_MAX_MS           5000
#define DUREE_DEFAUT_MS        1000
#define INTERVALLE_MIN_MS      100
#define ARRET_SI_HORS_LIGNE    true

// Même formule que shared/vehicule_commun/limites.py
static inline int pwmAutorise(float vBatterie) {
  float v = (vBatterie > 0 && vBatterie <= BAT_TENSION_MAX_V * 1.2f) ? vBatterie : BAT_TENSION_MAX_V;
  float dispo = v - CHUTE_L298N_V;
  if (dispo <= 0) return 0;
  int p = (int)(PWM_MAX * MOTEUR_TENSION_MAX_V / dispo);
  return p > PWM_MAX ? PWM_MAX : p;
}

static inline int vitesseVersPwm(float vitessePct, float vBatterie) {
  if (vitessePct <= 0) return 0;
  if (vitessePct > VITESSE_MAX_PCT) vitessePct = VITESSE_MAX_PCT;
  int haut = pwmAutorise(vBatterie);
  int bas = PWM_MIN_DEMARRAGE < haut ? PWM_MIN_DEMARRAGE : haut;
  return (int)(bas + (haut - bas) * vitessePct / 100.0f + 0.5f);
}
