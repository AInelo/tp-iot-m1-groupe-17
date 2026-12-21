# BACKEND : API et pont MQTT

FastAPI et SQLite. Le BACKEND reçoit les mesures du robot par **MQTT** (ou par HTTP en secours), refait le diagnostic, garde l'historique, envoie les alertes (Telegram) et relaie les commandes moteurs en appliquant `shared/limites.json`.

Pourquoi MQTT et pas HTTP, WebSocket, CoAP ou ESP-NOW : voir **[PROTOCOLES.md](PROTOCOLES.md)**.

## Lancer en local

```bash
cd BACKEND
docker compose up -d                                  # courtier Mosquitto sur 127.0.0.1:1883
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env                                  # puis changer CLES_APPAREILS et CLE_OPERATEUR
.venv/bin/uvicorn app.main:app --reload --port 8017   # http://localhost:8017/docs
.venv/bin/pytest                                      # 51 tests, sans courtier
```

Sans matériel : lancer `EMULATION/robot_virtuel.py`, qui se comporte comme l'ESP32.

## Routes

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/health` | API et état de la connexion MQTT |
| GET | `/api/etat?device_id=` | dernière mesure, en ligne ou non, messages de réparation, PWM autorisé |
| GET | `/api/historique?limite=` | mesures, de la plus ancienne à la plus récente |
| GET | `/api/alertes` | alertes PANNE, RAPPEL et RESOLU |
| GET/POST | `/api/commandes` | historique ; envoi d'une commande (en-tête `X-Cle-Operateur`) |
| POST | `/api/mesures` | envoi HTTP de secours (en-tête `X-Device-Key`) |
| GET | `/api/limites`, `/api/seuils`, `/api/scenarios` | contenu de `shared/` |

Règles appliquées aux commandes :
- action inconnue → 422 ;
- vitesse ou durée hors bornes → ramenée dans les bornes et signalée (`ajustements`) ;
- robot hors ligne ou en PANNE → 409, sauf `stop`, toujours accepté ;
- moins de 100 ms depuis la commande précédente → 409.

## Structure

```
app/
  main.py       routes
  service.py    traitement commun des mesures MQTT et HTTP, commandes
  mqtt.py       pont MQTT (paho) : abonnements, publication des commandes
  alertes.py    alertes sur changement d'état, sans répétition, rappel après ALERTE_RAPPEL_S
  telegram.py   envoi ; sans jeton, simple journal
  db.py         SQLite
  config.py     lecture de .env
mosquitto/      configuration du courtier (locale, sans mot de passe)
```

Le diagnostic et les limites viennent de `shared/vehicule_commun/`, le même code que pour l'EMULATION et la SIMULATION.

## Déploiement sur un serveur

1. Mosquitto avec TLS (8883), `allow_anonymous false`, un compte par appareil et une liste d'accès (voir PROTOCOLES.md § 7).
2. `.env` avec des clés longues et aléatoires (`python3 -c "import secrets;print(secrets.token_urlsafe(32))"`).
3. `uvicorn app.main:app --host 127.0.0.1 --port 8017` derrière un proxy HTTPS (Caddy ou Nginx), avec `CORS_ORIGINS` réglé sur l'URL du tableau de bord.
