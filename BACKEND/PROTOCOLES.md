# Quel protocole entre l'ESP32 et le serveur ?

**Choix : MQTT sur Wi-Fi**, avec une connexion TCP gardée ouverte, le Wi-Fi en veille modem, des messages JSON courts et l'envoi « périodique + sur changement ». HTTP reste disponible en secours (`POST /api/mesures`).

## 1. Ce qu'il faut transporter

| Sens | Contenu | Fréquence | Exigence |
|---|---|---|---|
| Robot → serveur | 4 mesures, état, pannes | toutes les 5 s, et tout de suite si l'état change | perdre une mesure n'est pas grave |
| Serveur ou PC → robot | commandes : avancer, reculer, stop… | à la demande | **doit arriver vite, sans que le robot interroge le serveur** |
| Robot → serveur | « je suis en ligne / hors ligne » | à chaque changement | le serveur doit savoir quand le robot disparaît |

Le deuxième point élimine tout protocole où seul le robot peut parler en premier.

## 2. Ce qui coûte de l'énergie sur l'ESP32

La radio Wi-Fi consomme beaucoup plus que le calcul :

| Mode de l'ESP32 | Courant (ordre de grandeur, fiche Espressif) |
|---|---|
| Émission Wi-Fi | 160 à 260 mA |
| Réception Wi-Fi | ≈ 100 mA |
| Wi-Fi connecté, **veille modem** (radio coupée entre deux balises du point d'accès) | ≈ 20 à 30 mA en moyenne |
| Sommeil léger | < 1 mA (le Wi-Fi est alors déconnecté) |

Économiser l'énergie revient donc à **laisser la radio éteinte le plus longtemps possible** :
1. pas de nouvelle connexion TCP, et encore moins TLS, pour chaque message ;
2. des messages courts ;
3. pas d'interrogation régulière du serveur (« y a-t-il une commande pour moi ? »).

> Ordre de grandeur pour notre robot : les moteurs tirent 300 à 500 mA en marche. Le gain radio (quelques dizaines de mA) compte surtout quand l'ESP32 a sa propre batterie USB, ce que nous recommandons avec des piles salines (voir la carte du montage).

## 3. Les options comparées

| Protocole | Connexion | Commande vers le robot | Octets par mesure (≈) | Énergie | Verdict |
|---|---|---|---|---|---|
| HTTP POST, une connexion par envoi | nouvelle connexion TCP (et TLS) à chaque fois | **impossible** sans interroger le serveur en boucle | 400 à 600 (en-têtes) | mauvaise : poignée de main à chaque envoi, interrogation pour les commandes | secours seulement |
| HTTP avec interrogation longue | une requête en attente permanente | possible, mais lourd | 400 à 600 | moyenne | non |
| WebSocket | une connexion persistante | oui | 150 à 200 | bonne | possible, mais il faudrait réinventer la qualité de service et la détection de déconnexion |
| **MQTT** | **une connexion persistante** | **oui, poussée par le serveur** | **≈ 150 (en-tête MQTT : 2 à 5 octets)** | **bonne : un ping de 2 octets par minute au repos** | **retenu** |
| CoAP (UDP) | sans connexion | difficile derrière un routeur (le serveur ne peut pas joindre le robot) | ≈ 100 | très bonne | non : bibliothèques ESP32 peu matures, pas de serveur standard |
| ESP-NOW | radio directe entre ESP32, sans point d'accès | oui | ≈ 100 | excellente | non : pas d'Internet, il faudrait un 2e ESP32 passerelle |
| Bluetooth BLE | appairage avec un téléphone | oui | ≈ 20 | excellente | non : portée de quelques mètres, pas de tableau de bord à distance |

## 4. Pourquoi MQTT

- **Une seule connexion**, ouverte au démarrage et gardée. Au repos, seul un ping de 2 octets passe toutes les 60 s (`keepalive`).
- **Les commandes arrivent tout de suite** : le serveur publie, le courtier transmet au robot déjà connecté. Aucune interrogation.
- **Qualité de service au choix, message par message** :
  - QoS 0 (« au plus une fois ») pour les mesures : rien n'est renvoyé, c'est le moins coûteux ;
  - QoS 1 (« au moins une fois ») pour les commandes et les acquittements.
- **Détection de déconnexion intégrée** : à la connexion, le robot confie au courtier un message « hors_ligne » (testament, *Last Will*). Si le robot disparaît (piles, Wi-Fi), le courtier le publie lui-même.
- **Messages retenus** : le dernier état « en_ligne / hors_ligne » est gardé par le courtier, donc un tableau de bord qui arrive tard le connaît immédiatement.
- **Bibliothèques mûres sur ESP32** : PubSubClient (Arduino) ou le client MQTT d'ESP-IDF. Côté serveur : Mosquitto (courtier) et paho-mqtt (Python).
- **Plusieurs clients** sans rien changer au robot : BACKEND, scripts de SIMULATION, robot virtuel d'EMULATION.

## 5. Le protocole retenu

Courtier : **Mosquitto**. Port 1883 en local ; en production, 8883 avec TLS et identifiants.

| Sujet | Sens | QoS | Retenu | Contenu |
|---|---|---|---|---|
| `vehicule/<id>/mesures` | robot → | 0 | non | `shared/contrat_mesure.schema.json` |
| `vehicule/<id>/connexion` | robot → (et testament) | 1 | **oui** | `"en_ligne"` ou `"hors_ligne"` |
| `vehicule/<id>/commande` | → robot | 1 | non | `{"id", "action", "vitesse_pct", "duree_ms"}` |
| `vehicule/<id>/ack` | robot → | 1 | non | `{"id", "statut": "executee" \| "ajustee" \| "refusee", "raison", "pwm"}` |
| `vehicule/<id>/emulation` | PC → robot virtuel | 1 | non | injection de pannes (robot virtuel uniquement) |

Exemple de mesure (≈ 150 octets) :

```json
{"device_id":"robot-17","seq":1532,"uptime_ms":765000,
 "mesures":{"temperature_c":42.5,"vibration_g":0.31,"pression_pct":68,"batterie_v":8.12},
 "etat":"OK","pannes":[],"moteurs_actifs":true,"pwm":[0,0],"source":"esp32"}
```

## 6. Réglages côté ESP32 pour économiser

1. `WiFi.setSleep(true)` : veille modem, activée par défaut avec le Wi-Fi seul.
2. `keepalive` MQTT à 60 s : pas de trafic inutile au repos.
3. **Envoi périodique (5 s) et sur changement d'état** : une panne part immédiatement, sans attendre la période.
4. JSON court avec des clés fixes, sans espaces.
5. Reconnexion avec attente croissante (1 s, 2 s, 4 s… jusqu'à 30 s) : un serveur absent ne vide pas la batterie (scénario 12).
6. **La sécurité ne dépend jamais du réseau** : l'arrêt des moteurs est décidé sur l'ESP32. Une commande a toujours une durée maximale (`limites.json` : 5 s), puis le robot s'arrête seul. Sans connexion, il s'arrête aussi (`arret_si_hors_ligne`).

## 7. Sécurité

| Où | Mesure |
|---|---|
| Local | Mosquitto sans mot de passe, écoute seulement sur la machine (`127.0.0.1`) |
| Production | TLS (port 8883), un identifiant par appareil, liste d'accès : le robot ne peut écrire que sous `vehicule/robot-17/…` |
| Commandes depuis le tableau de bord | clé opérateur (`X-Cle-Operateur`), jamais écrite dans le code |
| Dépôt public | aucun mot de passe dans Git : `.env` et `secrets.h` sont ignorés |
