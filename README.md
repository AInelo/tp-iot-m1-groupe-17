# Projet IoT véhicule – Groupe 17

Système IoT de détection automatique des pannes d'un véhicule (châssis robot) et d'aide à la réparation.
Master 1 Intelligence Artificielle, IFRI (UAC), 2026-2027 – cours d'introduction à l'IoT.

## Fonctionnement

```
Capteurs ──► ESP32 : lire → diagnostiquer → arrêter les moteurs si panne
                │  ▲
     MQTT (Wi-Fi)│  │commandes bornées par shared/limites.json
                ▼  │
          Mosquitto ◄──► BACKEND FastAPI ──► FRONTEND (tableau de bord)
                │                  └──────► Alerte Telegram
                └──► SIMULATION (scripts PC) · EMULATION (robot virtuel)
```

La décision d'arrêter les moteurs est prise sur l'ESP32 : elle fonctionne même sans Internet.

## Documentation

1. [Objectifs et équipements](docs/01_objectifs_et_equipements.md)
2. [Architecture détaillée](docs/02_architecture_detaillee.md)

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `shared/` | **source unique** : `limites.json` (limites matérielles), `seuils.json` (pannes), `scenarios.json`, contrat de données, module Python `vehicule_commun` |
| `firmware/` | programme ESP32 ; `tools/generer_seuils_h.py` génère `seuils.h` et `limites.h` |
| `arduino/` | code de base de Caleb |
| `BACKEND/` | API FastAPI, pont MQTT, SQLite, alertes. Choix du protocole : [PROTOCOLES.md](BACKEND/PROTOCOLES.md) |
| `FRONTEND/` | tableau de bord React : direct, historique, alertes, pilotage, limites |
| `EMULATION/` | robot virtuel (sans piles) et simulation Wokwi du vrai firmware |
| `SIMULATION/` | scripts PC : piloter, séquence des 6 tests moteurs, rejouer les scénarios |
| `HELPER/` | installation des outils ESP32 sous Linux, croquis de test |
| `docs/` | documentation du projet |

## Lancer tout le système sans matériel

```bash
cd BACKEND && docker compose up -d                       # 1. courtier MQTT
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cp .env.example .env
.venv/bin/uvicorn app.main:app --reload --port 8017      # 2. API  → http://localhost:8017/docs
../BACKEND/.venv/bin/python ../EMULATION/robot_virtuel.py   # 3. robot virtuel (autre terminal)
cd ../FRONTEND && pnpm install && pnpm dev               # 4. tableau de bord → http://localhost:3017
cd ../SIMULATION && ../BACKEND/.venv/bin/python sequence_tests.py   # 5. tests moteurs à distance
```

Tests : `cd BACKEND && .venv/bin/pytest` (diagnostic, limites, alertes, API).

Après une modification de `shared/limites.json` ou `shared/seuils.json` : `python3 firmware/tools/generer_seuils_h.py`.

Firmware : copier `firmware/vehicule_iot/secrets.example.h` en `secrets.h`. Pour compiler et téléverser, voir `HELPER/README.md`.

## Règles

- **Dépôt public : aucun mot de passe, clé ou token dans Git.** Les secrets vont dans `secrets.h` et `.env`.
- Un seuil se modifie uniquement dans `shared/seuils.json`, une limite matérielle uniquement dans `shared/limites.json`.
- Une branche par personne ou par module, fusion par pull request.
