# Architecture détaillée – Projet IoT véhicule, Groupe 17

> **Pour qui :** les membres du groupe et les agents de code qui construisent le projet **en local**.
> **À lire d'abord :** `01_objectifs_et_equipements.md` (objectifs, matériel, pannes, scénarios).
> **Règle d'or :** chaque composant doit fonctionner **sans le matériel réel** (Wokwi ou simulateur). Le matériel ne fait que remplacer la simulation.

> ⚠️ **État actuel du dépôt (16/12/2026) : squelette vide.**
> Pour l'instant, le dépôt ne contient que **l'arborescence du § 1 avec des fichiers vides** (ou une seule ligne de commentaire indiquant leur rôle et leur responsable). Rien n'est encore codé.
> Ce document décrit **ce que chaque fichier devra contenir**. Il ne décrit pas l'existant. Les fichiers sont remplis au fur et à mesure, dans l'ordre du § 9.
> Un agent qui reprend le projet doit d'abord vérifier quels fichiers sont encore vides (`find . -type f -empty`), puis reprendre à la première étape du § 9 non terminée.

---

## 0. Vue d'ensemble

```
                       ┌──────────────────────────────┐
  Capteurs (réels      │  ESP32  (firmware C++)        │
  ou Wokwi) ─────────► │  lire → diagnostiquer → agir  │──► L298N / LED (arrêt moteurs)
                       └──────────────┬───────────────┘
                                      │ HTTP POST JSON (toutes les 5 s)
                                      ▼
  Simulateur ────────────────►  API FastAPI (Python) ──► SQLite
  (CLI Python ou page React)        │      │
                                    │      └──► Bot Telegram (alertes sur changement d'état)
                                    ▼
                           Tableau de bord React (Vite)
                           pages : Direct · Historique · Simulation
```

**Une seule logique de diagnostic, écrite deux fois et testée sur les mêmes scénarios :**
- en C++ dans le firmware (décision de sécurité locale) ;
- en Python dans l'API (pour les données de simulation qui n'ont pas d'état calculé).
Les deux lisent les seuils du même fichier `shared/seuils.json` (le firmware via un `seuils.h` généré).

---

## 1. Arborescence du dépôt

> Arborescence **cible**. Au départ, tous ces fichiers existent mais sont **vides**. Seuls `README.md`, `.gitignore` et les deux documents de `docs/` sont rédigés.

```
tp-iot-m1-groupe-17/
├── README.md                     # démarrage rapide (commandes du § 9)
├── .gitignore                    # secrets.h, .env, *.db, node_modules, build/, .pio/
├── docs/
│   ├── 01_objectifs_et_equipements.md
│   └── 02_architecture_detaillee.md
├── shared/
│   ├── seuils.json               # SOURCE UNIQUE des seuils et messages
│   ├── contrat_mesure.schema.json# JSON Schema du message ESP32 → API
│   └── scenarios.json            # les 12 scénarios (entrées + sorties attendues)
├── firmware/
│   ├── vehicule_iot/
│   │   ├── vehicule_iot.ino      # setup()/loop() seulement
│   │   ├── config.h              # broches, périodes
│   │   ├── seuils.h              # GÉNÉRÉ depuis shared/seuils.json (ne pas éditer)
│   │   ├── secrets.example.h     # modèle à copier en secrets.h
│   │   ├── capteurs.h/.cpp       # lecture des 4 capteurs        (Caleb)
│   │   ├── diagnostic.h/.cpp     # comparaison aux seuils         (Caleb)
│   │   ├── actions.h/.cpp        # moteurs, LED, messages         (Ricky)
│   │   └── reseau.h/.cpp         # Wi-Fi + envoi HTTP             (Lionel)
│   ├── wokwi/
│   │   ├── diagram.json          # circuit simulé
│   │   └── wokwi.toml            # pour l'extension VS Code / wokwi-cli
│   └── tools/
│       └── generer_seuils_h.py   # shared/seuils.json → firmware/vehicule_iot/seuils.h
├── serveur/
│   ├── pyproject.toml (ou requirements.txt)
│   ├── .env.example
│   ├── app/
│   │   ├── main.py               # FastAPI, routes, CORS
│   │   ├── config.py             # lecture des variables d'environnement
│   │   ├── modeles.py            # Pydantic : Mesure, Etat, Alerte
│   │   ├── db.py                 # SQLite (sqlite3 ou SQLModel)
│   │   ├── diagnostic.py         # même logique que diagnostic.cpp
│   │   ├── alertes.py            # transitions d'état + anti-spam
│   │   └── telegram.py           # envoi des messages
│   └── tests/
│       ├── test_diagnostic.py    # rejoue shared/scenarios.json
│       ├── test_api.py
│       └── test_alertes.py
├── simulateur/
│   └── simulateur.py             # CLI : envoie les scénarios à l'API
├── dashboard/
│   ├── package.json              # Vite + React (+ Recharts)
│   ├── .env.example              # VITE_API_URL
│   └── src/
│       ├── main.jsx, App.jsx
│       ├── api.js                # fetch vers l'API
│       ├── pages/Direct.jsx
│       ├── pages/Historique.jsx
│       ├── pages/Simulation.jsx
│       └── composants/ (Jauge, VoyantEtat, CarteAlerte, Courbe)
├── docker-compose.yml            # api + dashboard en local (optionnel)
└── .github/workflows/tests.yml   # pytest + build dashboard (+ wokwi-cli en option)
```

---

## 2. Fichiers partagés (`shared/`)

### 2.1 `seuils.json`

```json
{
  "version": 1,
  "periode_envoi_ms": 5000,
  "temperature": { "max_c": 60.0, "invalide_c": -127.0,
                   "message": "Moteur trop chaud : arrêter, laisser refroidir 10 min, vérifier que rien ne bloque les roues." },
  "vibration":   { "max_g": 1.5,
                   "message": "Vibrations fortes : resserrer les vis des roues et du support moteur." },
  "pression":    { "min_pct": 30.0,
                   "message": "Pression basse : chercher la fuite, regonfler." },
  "batterie":    { "min_v": 6.6, "pack_nominal_v": 7.4,
                   "message": "Batterie faible : recharger avant de repartir." },
  "capteur_hs":  { "message": "Capteur {capteur} ne répond pas : vérifier son câblage." }
}
```

Règles :
- une panne commence **strictement au-delà** du seuil (`temp > max_c`, `pression < min_pct`) ;
- `min_v` dépend du boîtier de piles : 6,6 V pour 2 × 18650 (7,4 V), 5,0 V pour 4 × AA (6 V). **À confirmer.**

### 2.2 Gravité et état global

| Code panne | Gravité | Action locale |
|---|---|---|
| `CAPTEUR_HS` | 3 | arrêt |
| `SURCHAUFFE` | 3 | arrêt |
| `VIBRATION` | 3 | arrêt |
| `BATTERIE_FAIBLE` | 2 | alerte, arrêt si < `min_v − 0,3` |
| `PRESSION_BASSE` | 1 | alerte, vitesse réduite à 50 % |

État global : `OK` (aucune panne), `ALERTE` (gravité maximale 1–2), `PANNE` (gravité maximale 3).
Les pannes sont triées par gravité décroissante ; le `message` principal est celui de la plus grave.

### 2.3 Contrat ESP32 → API (`contrat_mesure.schema.json`)

`POST /api/mesures`, en-tête `X-Device-Key: <clé>`, corps :

```json
{
  "device_id": "robot-17",
  "seq": 1532,
  "uptime_ms": 765000,
  "mesures": {
    "temperature_c": 42.5,
    "vibration_g": 0.31,
    "pression_pct": 68.0,
    "batterie_v": 7.12
  },
  "etat": "OK",
  "pannes": [],
  "message": "",
  "moteurs_actifs": true,
  "source": "esp32"
}
```

- `source` ∈ `esp32` | `wokwi` | `simulateur`.
- `etat`, `pannes` et `message` sont **optionnels** : s'ils manquent (simulateur), l'API les calcule avec `diagnostic.py`.
- Une valeur illisible est envoyée à `null` et produit la panne `CAPTEUR_HS`.
- Le serveur ajoute lui-même l'horodatage `recu_a` (l'ESP32 n'a pas d'horloge fiable).

### 2.4 `scenarios.json`

Liste d'objets `{ "id", "nom", "mesures", "attendu": { "etat", "pannes", "moteurs_actifs" } }` pour les 12 scénarios du document 01, plus des **séquences** pour les scénarios 9 à 12 (liste d'étapes avec durées). Ce fichier sert à la fois :
- aux tests Python (`test_diagnostic.py`) ;
- au simulateur CLI et aux boutons de la page Simulation ;
- de check-list pour les tests dans Wokwi et sur le matériel.

---

## 3. Firmware ESP32 (C++ Arduino)

### 3.1 Brochage (`config.h`)

| Élément | Broche ESP32 | Remarque |
|---|---|---|
| DS18B20 DATA | GPIO 4 | tirage 4,7 kΩ vers 3,3 V |
| MPU6050 SDA / SCL | GPIO 21 / GPIO 22 | I²C par défaut, adresse 0x68 |
| Pression (ou potentiomètre) | GPIO 34 | **ADC1** (entrée seule) |
| Batterie (sortie du pont diviseur) | GPIO 35 | **ADC1** (entrée seule) |
| L298N IN1 / IN2 | GPIO 25 / 26 | moteur gauche |
| L298N IN3 / IN4 | GPIO 27 / 33 | moteur droit |
| L298N ENA / ENB | GPIO 32 / 13 | PWM (LEDC) |
| LED verte (OK) | GPIO 19 | + résistance 220 Ω |
| LED rouge (panne) | GPIO 18 | + résistance 220 Ω |
| Buzzer (optionnel) | GPIO 23 | |

Contraintes :
- **ADC2 est inutilisable quand le Wi-Fi est actif** → les entrées analogiques restent sur ADC1 (GPIO 32–39).
- Éviter les broches de démarrage GPIO 0, 2, 12 et 15 pour les capteurs.
- Masse commune entre l'ESP32, le L298N et le boîtier de piles.

### 3.2 Pont diviseur de la batterie

`V_adc = V_bat × R2 / (R1 + R2)`, avec **R1 = 22 kΩ, R2 = 10 kΩ** → 8,4 V donnent 2,63 V (< 3,3 V).
Lecture : `analogReadMilliVolts(35)` (calibrée) puis `V_bat = V_adc × (R1 + R2) / R2`. Moyenne de 10 lectures.

### 3.3 Boucle principale (non bloquante)

```
setup(): Serial 115200, capteurs_init(), actions_init(), reseau_init()  // Wi-Fi non bloquant
loop():
  toutes les 500 ms : m = capteurs_lire(); d = diagnostiquer(m); actions_appliquer(d)
  toutes les periode_envoi_ms : reseau_envoyer(m, d)   // ne bloque jamais la sécurité
  reseau_entretenir()                                   // reconnexion Wi-Fi si coupé
```

- **Aucun `delay()` long** : on utilise `millis()`. La sécurité (lecture → arrêt) tourne même sans réseau.
- `reseau_envoyer` : `HTTPClient` avec un timeout de 2 s ; en cas d'échec, on journalise sur le port série et on continue (scénario 12).
- Wi-Fi : `WiFi.begin()` puis vérification de l'état à chaque tour ; nouvelle tentative toutes les 10 s (scénario 11).
- Le moniteur série affiche chaque cycle : `T=42.5C V=0.31g P=68% B=7.12V | OK`.

### 3.4 Modules

| Fichier | Fonctions | Bibliothèques |
|---|---|---|
| `capteurs.cpp` | `capteurs_init()`, `Mesures capteurs_lire()` | OneWire, DallasTemperature, Adafruit MPU6050 + Adafruit Unified Sensor |
| `diagnostic.cpp` | `Diagnostic diagnostiquer(const Mesures&)` (fonction pure, sans E/S) | – |
| `actions.cpp` | `actions_init()`, `actions_appliquer(const Diagnostic&)`, `moteurs_marche(vitesse)`, `moteurs_stop()` | – (LEDC pour le PWM) |
| `reseau.cpp` | `reseau_init()`, `reseau_entretenir()`, `reseau_envoyer(...)` | WiFi, HTTPClient, ArduinoJson |

Vibration : `g = |√(ax² + ay² + az²) / 9,81 − 1|` (écart à la gravité au repos), lissé sur 5 lectures.

### 3.5 Secrets (`secrets.example.h` → `secrets.h`, ignoré par Git)

```cpp
#define WIFI_SSID     "Wokwi-GUEST"   // en simulation ; vrai réseau sur le matériel
#define WIFI_PASSWORD ""
#define API_URL       "http://localhost:8000/api/mesures"   // ou https://<sous-domaine>/api/mesures
#define DEVICE_KEY    "changer-moi"
```

En HTTPS sur le vrai serveur, utiliser `WiFiClientSecure` ; `setInsecure()` est toléré pour le TP, avec une mention dans le rapport.

### 3.6 Simulation Wokwi (`firmware/wokwi/diagram.json`)

Composants : `board-esp32-devkit-c-v4`, `wokwi-ds18b20`, `wokwi-mpu6050`, 2 × `wokwi-potentiometer` (pression, batterie), 4 LED (2 pour les moteurs gauche/droit, verte, rouge) avec résistances, `wokwi-buzzer` en option. Le L298N est remplacé par les LED moteurs (même broches IN1/IN3).

- Wi-Fi : `Wokwi-GUEST`, mot de passe vide. La carte simulée **sort** vers Internet : elle peut envoyer à l'API du sous-domaine. Pour une API sur `localhost`, utiliser l'extension VS Code ou exposer l'API publiquement.
- Dans le potentiomètre « batterie », 0–100 % correspond à 0–8,4 V après le pont diviseur.
- `wokwi.toml` pointe vers le binaire compilé (`arduino-cli compile` ou PlatformIO).

---

## 4. API (Python, FastAPI)

### 4.1 Variables d'environnement (`.env.example`)

```
DATABASE_URL=sqlite:///./vehicule.db
DEVICE_KEYS=changer-moi,cle-simulateur
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
ALERTE_COOLDOWN_S=300
CORS_ORIGINS=http://localhost:5173
SEUILS_PATH=../shared/seuils.json
```

Si `TELEGRAM_BOT_TOKEN` est vide, les alertes sont seulement journalisées (mode développement).

### 4.2 Routes

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/api/mesures` | reçoit une mesure (clé requise), calcule l'état s'il manque, enregistre, déclenche les alertes |
| GET | `/api/etat?device_id=robot-17` | dernière mesure + état + âge en secondes (`en_ligne` = moins de 20 s) |
| GET | `/api/historique?device_id=&limite=200` | dernières mesures, pour les courbes |
| GET | `/api/alertes?limite=50` | journal des alertes |
| GET | `/api/seuils` | contenu de `seuils.json` (le tableau de bord affiche les lignes de seuil) |
| GET | `/api/scenarios` | contenu de `scenarios.json` (boutons de la page Simulation) |
| GET | `/api/health` | `{"ok": true}` |

### 4.3 Base SQLite

```sql
CREATE TABLE mesures (
  id INTEGER PRIMARY KEY, device_id TEXT, source TEXT, seq INTEGER,
  recu_a TEXT,                      -- ISO 8601, heure du serveur
  temperature_c REAL, vibration_g REAL, pression_pct REAL, batterie_v REAL,
  etat TEXT, pannes TEXT,           -- pannes : JSON
  message TEXT, moteurs_actifs INTEGER
);
CREATE TABLE alertes (
  id INTEGER PRIMARY KEY, device_id TEXT, cree_a TEXT,
  type TEXT,                        -- 'PANNE' | 'RESOLU'
  pannes TEXT, message TEXT, envoyee INTEGER
);
CREATE INDEX idx_mesures_device ON mesures(device_id, id);
```

### 4.4 Alertes (`alertes.py`) : anti-spam

- Mémoriser, par `device_id`, l'ensemble des codes de panne actifs.
- **Nouvelle panne** (code absent de l'ensemble) → une alerte `PANNE`.
- **Panne qui continue** → rien, sauf rappel après `ALERTE_COOLDOWN_S` (scénario 10).
- **Plus aucune panne** après un état ≠ OK → une alerte `RESOLU` (scénario 9).
- Format Telegram : `🚨 robot-17 – PANNE\nSurchauffe : 64,2 °C (seuil 60 °C)\n→ Moteur trop chaud : …`

### 4.5 Tests (pytest)

- `test_diagnostic.py` : rejoue chaque scénario de `scenarios.json` et compare `etat` et `pannes`.
- `test_alertes.py` : séquences OK → PANNE → PANNE (× 10) → OK ⇒ exactement 2 alertes.
- `test_api.py` : clé manquante → 401 ; mesure valide → 201 ; `/api/etat` renvoie la dernière mesure.

---

## 5. Tableau de bord (React + Vite)

### 5.1 Page « Direct » (`/`)
- 4 jauges (température, vibration, pression, batterie) avec la ligne du seuil, colorées selon l'état.
- Voyant global : OK (vert), ALERTE (orange), PANNE (rouge), HORS LIGNE (gris si plus de 20 s sans données).
- Encadré « Quoi réparer » : le message de la panne la plus grave.
- Rafraîchissement : `GET /api/etat` toutes les 2 s.

### 5.2 Page « Historique » (`/historique`)
- Une courbe par grandeur (Recharts), avec la ligne de seuil.
- Journal des alertes (date, type, message).

### 5.3 Page « Simulation » (`/simulation`)
- 4 curseurs (plages : 0–100 °C, 0–3 g, 0–100 %, 0–9 V), un interrupteur « envoi continu » (toutes les 2 s) et un bouton « envoyer une fois ».
- Un bouton par scénario de `/api/scenarios`. Les scénarios en séquence (9 à 12) se jouent pas à pas, avec une minuterie.
- Envoi : `POST /api/mesures` avec `source: "simulateur"`, `device_id: "robot-17"` et la clé de simulation, **sans** `etat` (l'API le calcule).
- Bandeau visible « MODE SIMULATION » pour ne pas confondre avec le robot réel.

### 5.4 Configuration
`VITE_API_URL=http://localhost:8000`. La clé de simulation est saisie dans la page (stockée dans `localStorage`), jamais écrite dans le code.

---

## 6. Simulateur en ligne de commande (`simulateur/simulateur.py`)

```
python simulateur.py --api http://localhost:8000 --cle cle-simulateur --scenario surchauffe
python simulateur.py --scenario tout          # enchaîne les 12, affiche OK/ÉCHEC pour chacun
python simulateur.py --aleatoire --duree 120  # valeurs normales bruitées + pannes au hasard
```

Pour chaque scénario : envoyer les mesures, lire `/api/etat`, comparer avec `attendu`, afficher un tableau récapitulatif. Code de sortie ≠ 0 en cas d'échec (utilisable en CI).

---

## 7. Lancer en local

```bash
# API
cd serveur && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && cp .env.example .env
uvicorn app.main:app --reload --port 8000

# Tableau de bord
cd dashboard && npm install && cp .env.example .env && npm run dev   # http://localhost:5173

# Tests
cd serveur && pytest
python simulateur/simulateur.py --scenario tout

# Seuils firmware
python firmware/tools/generer_seuils_h.py   # à relancer après chaque modification de shared/seuils.json
```

Option : `docker compose up` lance l'API (port 8000) et le tableau de bord (port 5173).

## 8. Déploiement (après validation locale)

- API et build du tableau de bord sur le serveur personnel, derrière nginx, sur un sous-domaine en HTTPS.
- `/` sert le build React ; `/api/` est relayé vers uvicorn.
- Le `.env` de production reste sur le serveur, jamais dans Git.

---

## 9. Ordre de construction (pour les agents)

| Étape | À construire | Terminé quand |
|---|---|---|
| 1 | `shared/` : `seuils.json`, schéma, `scenarios.json` (12 scénarios) | les fichiers sont valides et relus par l'équipe |
| 2 | `serveur/app/diagnostic.py` + `test_diagnostic.py` | les 12 scénarios passent |
| 3 | API complète (routes, SQLite, alertes en journal) + tests | `pytest` est vert |
| 4 | `simulateur.py` | `--scenario tout` est vert contre l'API locale |
| 5 | Tableau de bord : Direct + Historique | il affiche les données envoyées par le simulateur |
| 6 | Page Simulation | les curseurs changent l'état en moins de 3 s |
| 7 | Telegram | une alerte par panne, une « résolu », pas de spam |
| 8 | Firmware : `generer_seuils_h.py`, `diagnostic.cpp` (même logique), `reseau.cpp` | il compile ; le moniteur série est correct dans Wokwi |
| 9 | `diagram.json` Wokwi + firmware complet | les 12 scénarios sont reproduits dans Wokwi |
| 10 | Matériel réel | mêmes résultats que Wokwi ; seuils ajustés dans `seuils.json` |

## 10. Conventions

- Code et commentaires en français ; noms de variables sans accents.
- Une branche par personne ou par module (`firmware-capteurs`, `iot-dashboard`…), fusion par pull request.
- Fichiers déposés dans le Drive : `type_sujet_Prénom_Jour` (ex. `capture_dashboard_Lionel_J4.png`).
- **Jamais de secrets dans Git** : `secrets.h`, `.env` et `*.db` sont dans `.gitignore`. Vérifier avec `git status` avant chaque commit.
- Toute modification d'un seuil se fait **uniquement** dans `shared/seuils.json`, puis on régénère `seuils.h` et on relance les tests.

---

> **Mise à jour (décembre 2026) : restructuration du dépôt.** `serveur/`, `dashboard/` et `simulateur/` sont remplacés par `BACKEND/`, `FRONTEND/`, `EMULATION/` et `SIMULATION/`. Le transport principal est maintenant **MQTT** (voir `BACKEND/PROTOCOLES.md`), avec HTTP en secours. L'alimentation réelle est de **6 piles AA salines** (et non 4) : les limites électriques sont dans `shared/limites.json`. Le README racine fait foi pour l'organisation.
