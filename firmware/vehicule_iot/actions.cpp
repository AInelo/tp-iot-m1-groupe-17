// Moteurs (L298N), LED et buzzer.
#include <Arduino.h>
#include <math.h>
#include <string.h>

#include "config.h"
#include "limites.h"
#include "actions.h"

static portMUX_TYPE verrou = portMUX_INITIALIZER_UNLOCKED;
static float pwmApplique[2] = {0, 0};   // avec rampe
static int pwmCible[2] = {0, 0};
static uint32_t finCommande = 0, pauseJusqua = 0, derniereCommande = 0;
static bool securite = false;           // arrêt forcé par le diagnostic : seul « stop » est accepté

static void ecrireMoteur(int pinEn, int pinA, int pinB, int pwm) {
  digitalWrite(pinA, pwm > 0 ? HIGH : LOW);
  digitalWrite(pinB, pwm < 0 ? HIGH : LOW);
  ledcWrite(pinEn, abs(pwm));
}

void actionsInitialiser() {
  for (int p : {PIN_IN1, PIN_IN2, PIN_IN3, PIN_IN4, PIN_BUZZER, PIN_LED_ROUGE, PIN_LED_VERTE}) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  ledcAttach(PIN_ENA, PWM_FREQUENCE_HZ, PWM_RESOLUTION);
  ledcAttach(PIN_ENB, PWM_FREQUENCE_HZ, PWM_RESOLUTION);
  ecrireMoteur(PIN_ENA, PIN_IN1, PIN_IN2, 0);
  ecrireMoteur(PIN_ENB, PIN_IN3, PIN_IN4, 0);
}

void actionsArreter(const char* pourquoi) {
  bool roulait;
  portENTER_CRITICAL(&verrou);
  roulait = pwmApplique[0] != 0 || pwmApplique[1] != 0 || pwmCible[0] != 0 || pwmCible[1] != 0;
  pwmCible[0] = pwmCible[1] = 0;
  pwmApplique[0] = pwmApplique[1] = 0;
  portEXIT_CRITICAL(&verrou);
  ecrireMoteur(PIN_ENA, PIN_IN1, PIN_IN2, 0);
  ecrireMoteur(PIN_ENB, PIN_IN3, PIN_IN4, 0);
  if (roulait) Serial.printf("[moteurs] ARRÊT : %s\n", pourquoi);
}

void actionsPwm(int pwm[2]) {
  portENTER_CRITICAL(&verrou);
  pwm[0] = lroundf(pwmApplique[0]);
  pwm[1] = lroundf(pwmApplique[1]);
  portEXIT_CRITICAL(&verrou);
}

void actionsSecurite(const Diagnostic& d) {
  bool panne = strcmp(d.etat, "OK") != 0;
  digitalWrite(PIN_LED_ROUGE, panne);
  digitalWrite(PIN_LED_VERTE, !panne);
  digitalWrite(PIN_BUZZER, !d.moteursActifs);
  if (!d.moteursActifs) {
    if (!securite) Serial.printf("[sécurité] %s : %s\n", d.etat, d.message);
    securite = true;
    actionsArreter("panne détectée par le robot");
  } else if (securite) {
    securite = false;
    Serial.println("[sécurité] retour à la normale");
  }
}

static const struct { const char* nom; int8_t gauche, droit; } SENS[] = {
  {"avancer", 1, 1}, {"reculer", -1, -1}, {"gauche", -1, 1}, {"droite", 1, -1}, {"stop", 0, 0},
};

Acquittement actionsCommande(const CommandeBrute& c, float batterieV) {
  Acquittement a = {};
  strncpy(a.id, c.id, sizeof a.id - 1);
  a.statut = "refusee";

  int sens = -1;
  for (int i = 0; i < 5; i++)
    if (strcmp(c.action, SENS[i].nom) == 0) sens = i;
  if (sens < 0) {
    snprintf(a.raison, sizeof a.raison, "action inconnue : '%s'", c.action);
    return a;
  }
  bool stop = sens == 4;
  uint32_t maintenant = millis();
  if (!stop && securite) {
    strcpy(a.raison, "robot en panne : seul stop est accepté");
    return a;
  }
  if (!stop && maintenant - derniereCommande < INTERVALLE_MIN_MS) {
    snprintf(a.raison, sizeof a.raison, "commandes trop rapprochées (minimum %d ms)", INTERVALLE_MIN_MS);
    return a;
  }

  float vitesse = stop ? 0 : (isnan(c.vitessePct) ? 50 : c.vitessePct);
  float duree = stop ? 0 : (isnan(c.dureeMs) ? DUREE_DEFAUT_MS : c.dureeMs);
  a.statut = "executee";
  if (!stop && (vitesse < 0 || vitesse > VITESSE_MAX_PCT)) {
    float v = constrain(vitesse, 0, VITESSE_MAX_PCT);
    snprintf(a.raison, sizeof a.raison, "vitesse ramenée de %g à %g %%", vitesse, v);
    vitesse = v;
    a.statut = "ajustee";
  }
  if (!stop && !(duree > 0 && duree <= DUREE_MAX_MS)) {
    float d = constrain(duree, INTERVALLE_MIN_MS, DUREE_MAX_MS);
    size_t n = strlen(a.raison);
    snprintf(a.raison + n, sizeof a.raison - n, "%sdurée ramenée de %g à %g ms", n ? "; " : "", duree, d);
    duree = d;
    a.statut = "ajustee";
  }

  int pwm = vitesseVersPwm(roundf(vitesse), batterieV);
  int nouvelle[2] = {SENS[sens].gauche * pwm, SENS[sens].droit * pwm};
  portENTER_CRITICAL(&verrou);
  // inversion de sens : arrêt puis pause, pour éviter la pointe de courant
  if (pwmApplique[0] * nouvelle[0] < 0 || pwmApplique[1] * nouvelle[1] < 0) {
    pwmApplique[0] = pwmApplique[1] = 0;
    pauseJusqua = maintenant + PAUSE_INVERSION_MS;
  }
  if (stop) pwmApplique[0] = pwmApplique[1] = 0;   // stop : sans rampe
  pwmCible[0] = nouvelle[0];
  pwmCible[1] = nouvelle[1];
  finCommande = maintenant + (uint32_t)lroundf(duree);
  derniereCommande = maintenant;
  portEXIT_CRITICAL(&verrou);
  a.pwm[0] = nouvelle[0];
  a.pwm[1] = nouvelle[1];
  return a;
}

void actionsTacheMoteurs(void*) {
  const float pasMax = RAMPE_PWM_PAR_S * PERIODE_MOTEURS_MS / 1000.0f;
  TickType_t reveil = xTaskGetTickCount();
  for (;;) {
    int sortie[2];
    uint32_t t = millis();
    portENTER_CRITICAL(&verrou);
    if ((int32_t)(t - finCommande) >= 0) pwmCible[0] = pwmCible[1] = 0;   // fin de la durée demandée
    bool pause = (int32_t)(t - pauseJusqua) < 0;
    for (int i = 0; i < 2; i++) {
      float cible = pause ? 0 : pwmCible[i];
      float ecart = cible - pwmApplique[i];
      pwmApplique[i] += constrain(ecart, -pasMax, pasMax);
      sortie[i] = lroundf(pwmApplique[i]);
    }
    portEXIT_CRITICAL(&verrou);
    ecrireMoteur(PIN_ENA, PIN_IN1, PIN_IN2, sortie[0]);
    ecrireMoteur(PIN_ENB, PIN_IN3, PIN_IN4, sortie[1]);
    vTaskDelayUntil(&reveil, pdMS_TO_TICKS(PERIODE_MOTEURS_MS));
  }
}
