/*
  Véhicule IoT - groupe 17 (IFRI, Master 1 IA) : programme lancé à chaque mise sous tension.

  Au démarrage, setup() prépare le matériel puis lance des tâches FreeRTOS qui tournent
  indéfiniment (l'équivalent des services systemd d'un Linux) :

    tâche           cœur  rôle
    reseau          0     Wi-Fi (plusieurs points d'accès, reconnexion), heure NTP, MQTT TLS vers le serveur
    led_reseau      0     LED bleue : clignote vite = cherche le Wi-Fi, lentement = cherche le serveur, fixe = connecté
    capteurs        1     toutes les PERIODE_ENVOI_MS : lecture, diagnostic, sécurité locale, envoi des mesures
    commandes       1     commandes reçues du serveur : contrôle des limites, exécution, acquittement
    moteurs         1     toutes les 20 ms : rampe, fin de durée, pause d'inversion

  La sécurité ne dépend jamais du réseau : une panne grave arrête les moteurs même hors ligne,
  et une perte du serveur arrête aussi les moteurs (ARRET_SI_HORS_LIGNE).

  Compilation et envoi : HELPER/televerser.sh ../firmware/vehicule_iot   (secrets.h requis : voir secrets.example.h)
  Bibliothèques : OneWire, DallasTemperature, Adafruit MPU6050, ArduinoJson (installées par HELPER/install.sh).
*/
#include <ArduinoJson.h>
#include <math.h>

#include "config.h"
#include "limites.h"
#include "seuils.h"
#include "capteurs.h"
#include "diagnostic.h"
#include "actions.h"
#include "reseau.h"

static volatile float derniereBatterieV = NAN;   // pour plafonner le PWM des commandes

static void ajouterValeur(JsonObject o, const char* cle, float v, int decimales) {
  if (isnan(v)) o[cle] = nullptr;
  else o[cle] = serialized(String(v, decimales));
}

static void tacheCapteurs(void*) {
  uint32_t seq = 0;
  TickType_t reveil = xTaskGetTickCount();
  for (;;) {
    Mesures m = capteursLire();
    derniereBatterieV = m.batterieV;
    Diagnostic d = diagnostiquer(m);
    actionsSecurite(d);   // décision LOCALE : n'attend pas le serveur

    JsonDocument doc;
    doc["device_id"] = DEVICE_ID;
    doc["seq"] = ++seq;
    doc["uptime_ms"] = millis();
    JsonObject mes = doc["mesures"].to<JsonObject>();
    ajouterValeur(mes, "temperature_c", m.temperatureC, 1);
    ajouterValeur(mes, "vibration_g", m.vibrationG, 2);
    ajouterValeur(mes, "pression_pct", m.pressionPct, 1);
    ajouterValeur(mes, "batterie_v", m.batterieV, 2);
    doc["etat"] = d.etat;
    JsonArray pannes = doc["pannes"].to<JsonArray>();
    for (int i = 0; i < NB_PANNES; i++)
      if (d.pannes[i]) pannes.add(NOMS_PANNES[i]);
    doc["message"] = d.message;
    doc["moteurs_actifs"] = d.moteursActifs;
    int pwm[2];
    actionsPwm(pwm);
    JsonArray p = doc["pwm"].to<JsonArray>();
    p.add(pwm[0]);
    p.add(pwm[1]);
    doc["source"] = "esp32";

    char json[512];
    size_t n = serializeJson(doc, json, sizeof json);
    bool envoye = reseauPublierMesure(json, n);
    Serial.printf("[mesure %lu] T=%.1f°C V=%.2fg P=%.0f%% B=%.2fV | %s %s%s\n", (unsigned long)seq, m.temperatureC,
                  m.vibrationG, m.pressionPct, m.batterieV, d.etat, d.message, envoye ? "" : "  (non envoyée : hors ligne)");
    vTaskDelayUntil(&reveil, pdMS_TO_TICKS(PERIODE_ENVOI_MS));
  }
}

static void tacheCommandes(void*) {
  CommandeBrute c;
  for (;;) {
    if (!reseauCommandeRecue(&c, 1000)) continue;
    Acquittement a = actionsCommande(c, derniereBatterieV);
    Serial.printf("[commande] %s %.0f%% %.0fms -> %s %s\n", c.action, c.vitessePct, c.dureeMs, a.statut, a.raison);
    reseauPublierAcquittement(a);
  }
}

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\n=== Véhicule IoT " DEVICE_ID " : démarrage ===");
  actionsInitialiser();          // moteurs à l'arrêt avant toute autre chose
  capteursInitialiser();
  reseauInitialiser();

  xTaskCreatePinnedToCore(reseauTache, "reseau", 6144, nullptr, 2, nullptr, 0);
  xTaskCreatePinnedToCore(reseauTacheLed, "led_reseau", 2048, nullptr, 1, nullptr, 0);
  xTaskCreatePinnedToCore(actionsTacheMoteurs, "moteurs", 3072, nullptr, 4, nullptr, 1);
  xTaskCreatePinnedToCore(tacheCommandes, "commandes", 4096, nullptr, 3, nullptr, 1);
  xTaskCreatePinnedToCore(tacheCapteurs, "capteurs", 6144, nullptr, 2, nullptr, 1);
}

void loop() {
  vTaskDelete(nullptr);   // tout se passe dans les tâches
}
