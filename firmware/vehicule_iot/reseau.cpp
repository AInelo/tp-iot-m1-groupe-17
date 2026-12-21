// Wi-Fi, heure NTP et MQTT (client esp-mqtt d'ESP-IDF : TLS, testament, reconnexion automatique).
//
// Sujets (shared/vehicule_commun/protocole.py) :
//   vehicule/<id>/mesures    -> QoS 0, toutes les PERIODE_ENVOI_MS
//   vehicule/<id>/connexion  -> QoS 1 retenu : « en_ligne », testament « hors_ligne »
//   vehicule/<id>/ack        -> QoS 1 : réponse à chaque commande
//   vehicule/<id>/commande   <- QoS 1 : {"id","action","vitesse_pct","duree_ms"}
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiMulti.h>
#include <ArduinoJson.h>
#include <mqtt_client.h>
#include <time.h>

#include "config.h"
#include "limites.h"
#include "secrets.h"
#include "certificats.h"
#include "reseau.h"

#define SUJET(canal) "vehicule/" DEVICE_ID "/" canal

static WiFiMulti wifiMulti;
static esp_mqtt_client_handle_t client = nullptr;
static volatile bool serveurConnecte = false;
static QueueHandle_t fileCommandes = nullptr;

EtatReseau reseauEtat() {
  if (serveurConnecte) return SERVEUR_CONNECTE;
  return WiFi.status() == WL_CONNECTED ? WIFI_CONNECTE : WIFI_RECHERCHE;
}

static void recevoirCommande(const char* data, int longueur) {
  JsonDocument doc;
  CommandeBrute c = {};
  c.vitessePct = c.dureeMs = NAN;
  if (deserializeJson(doc, data, longueur) || !doc.is<JsonObject>()) {
    strcpy(c.action, "?");                       // refusée par actionsCommande, avec acquittement
  } else {
    strlcpy(c.id, doc["id"] | "", sizeof c.id);
    strlcpy(c.action, doc["action"] | "", sizeof c.action);
    if (doc["vitesse_pct"].is<float>()) c.vitessePct = doc["vitesse_pct"].as<float>();
    if (doc["duree_ms"].is<float>()) c.dureeMs = doc["duree_ms"].as<float>();
  }
  if (xQueueSend(fileCommandes, &c, 0) != pdTRUE) Serial.println("[mqtt] file des commandes pleine : commande ignorée");
}

static void evenementMqtt(void*, esp_event_base_t, int32_t id, void* donnees) {
  auto e = static_cast<esp_mqtt_event_handle_t>(donnees);
  switch (id) {
    case MQTT_EVENT_CONNECTED:
      serveurConnecte = true;
      esp_mqtt_client_subscribe(client, SUJET("commande"), 1);
      esp_mqtt_client_publish(client, SUJET("connexion"), "en_ligne", 0, 1, 1);
      Serial.println("[mqtt] CONNECTÉ au serveur " MQTT_HOTE " : le tableau de bord affiche « Connecté à l'ESP32 »");
      break;
    case MQTT_EVENT_DISCONNECTED:
      if (serveurConnecte) Serial.println("[mqtt] connexion au serveur perdue, nouvel essai automatique");
      serveurConnecte = false;
      if (ARRET_SI_HORS_LIGNE) actionsArreter("serveur injoignable");
      break;
    case MQTT_EVENT_DATA:
      if (e->current_data_offset == 0 && e->data_len == e->total_data_len &&
          e->topic_len == (int)strlen(SUJET("commande")) && strncmp(e->topic, SUJET("commande"), e->topic_len) == 0)
        recevoirCommande(e->data, e->data_len);
      break;
    case MQTT_EVENT_ERROR:
      if (e->error_handle->error_type == MQTT_ERROR_TYPE_CONNECTION_REFUSED)
        Serial.printf("[mqtt] connexion REFUSÉE (code %d) : vérifier MQTT_MOT_DE_PASSE dans secrets.h\n",
                      e->error_handle->connect_return_code);
      else if (e->error_handle->error_type == MQTT_ERROR_TYPE_TCP_TRANSPORT)
        Serial.printf("[mqtt] erreur réseau/TLS (tls 0x%x, socket %d)\n", e->error_handle->esp_tls_last_esp_err,
                      e->error_handle->esp_transport_sock_errno);
      break;
    default:
      break;
  }
}

static void demarrerMqtt() {
  esp_mqtt_client_config_t cfg = {};
  cfg.broker.address.hostname = MQTT_HOTE;
  cfg.broker.address.port = MQTT_PORT;
  cfg.broker.address.transport = MQTT_TRANSPORT_OVER_SSL;
  cfg.broker.verification.certificate = CA_RACINES_PEM;
  cfg.credentials.client_id = DEVICE_ID;
  cfg.credentials.username = DEVICE_ID;
  cfg.credentials.authentication.password = MQTT_MOT_DE_PASSE;
  cfg.session.keepalive = MQTT_KEEPALIVE_S;
  cfg.session.last_will.topic = SUJET("connexion");
  cfg.session.last_will.msg = "hors_ligne";
  cfg.session.last_will.qos = 1;
  cfg.session.last_will.retain = 1;
  cfg.network.reconnect_timeout_ms = 5000;
  cfg.network.timeout_ms = 10000;
  cfg.buffer.size = 1024;
  cfg.task.stack_size = 6144;
  client = esp_mqtt_client_init(&cfg);
  esp_mqtt_client_register_event(client, (esp_mqtt_event_id_t)ESP_EVENT_ANY_ID, evenementMqtt, nullptr);
  esp_mqtt_client_start(client);
  Serial.printf("[mqtt] connexion à %s:%d (TLS)...\n", MQTT_HOTE, MQTT_PORT);
}

static bool attendreHeure() {
  // Le certificat TLS est vérifié par rapport à la date : il faut l'heure avant de se connecter.
  configTime(0, 0, NTP_1, NTP_2);
  for (int i = 0; i < 40; i++) {
    if (time(nullptr) > 1700000000) {
      time_t t = time(nullptr);
      Serial.printf("[ntp] heure synchronisée : %s", asctime(gmtime(&t)));
      return true;
    }
    vTaskDelay(pdMS_TO_TICKS(250));
  }
  Serial.println("[ntp] pas de réponse, nouvel essai");
  return false;
}

void reseauInitialiser() {
  fileCommandes = xQueueCreate(TAILLE_FILE_COMMANDES, sizeof(CommandeBrute));
}

void reseauTache(void*) {
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(DEVICE_ID);
  for (const auto& r : RESEAUX_WIFI) wifiMulti.addAP(r.ssid, r.motDePasse);
  if (strcmp(MQTT_MOT_DE_PASSE, "A_REMPLIR_DEPUIS_ENV_PROD") == 0)
    Serial.println("[mqtt] ATTENTION : MQTT_MOT_DE_PASSE n'est pas rempli dans secrets.h, le serveur refusera");

  bool wifiAnnonce = false;
  for (;;) {
    if (wifiMulti.run(10000) != WL_CONNECTED) {
      if (wifiAnnonce) Serial.println("[wifi] connexion perdue, recherche des points d'accès...");
      else Serial.printf("[wifi] recherche parmi %d point(s) d'accès...\n", (int)(sizeof RESEAUX_WIFI / sizeof RESEAUX_WIFI[0]));
      wifiAnnonce = false;
      vTaskDelay(pdMS_TO_TICKS(1000));
      continue;
    }
    if (!wifiAnnonce) {
      Serial.printf("[wifi] CONNECTÉ à « %s », IP %s, signal %d dBm\n", WiFi.SSID().c_str(),
                    WiFi.localIP().toString().c_str(), WiFi.RSSI());
      wifiAnnonce = true;
    }
    if (!client) {
      if (attendreHeure()) demarrerMqtt();
    }
    vTaskDelay(pdMS_TO_TICKS(2000));
  }
}

void reseauTacheLed(void*) {
  pinMode(PIN_LED_STATUT, OUTPUT);
  for (;;) {
    switch (reseauEtat()) {
      case WIFI_RECHERCHE:   digitalWrite(PIN_LED_STATUT, !digitalRead(PIN_LED_STATUT)); vTaskDelay(pdMS_TO_TICKS(100)); break;
      case WIFI_CONNECTE:    digitalWrite(PIN_LED_STATUT, !digitalRead(PIN_LED_STATUT)); vTaskDelay(pdMS_TO_TICKS(500)); break;
      case SERVEUR_CONNECTE: digitalWrite(PIN_LED_STATUT, HIGH); vTaskDelay(pdMS_TO_TICKS(250)); break;
    }
  }
}

bool reseauPublierMesure(const char* json, size_t longueur) {
  if (!serveurConnecte) return false;
  return esp_mqtt_client_publish(client, SUJET("mesures"), json, longueur, 0, 0) >= 0;
}

void reseauPublierAcquittement(const Acquittement& a) {
  if (!serveurConnecte) return;
  JsonDocument doc;
  doc["id"] = a.id;
  doc["statut"] = a.statut;
  doc["raison"] = a.raison;
  JsonArray pwm = doc["pwm"].to<JsonArray>();
  pwm.add(a.pwm[0]);
  pwm.add(a.pwm[1]);
  char tampon[256];
  size_t n = serializeJson(doc, tampon, sizeof tampon);
  esp_mqtt_client_publish(client, SUJET("ack"), tampon, n, 1, 0);
}

bool reseauCommandeRecue(CommandeBrute* c, uint32_t attenteMs) {
  return fileCommandes && xQueueReceive(fileCommandes, c, pdMS_TO_TICKS(attenteMs)) == pdTRUE;
}
