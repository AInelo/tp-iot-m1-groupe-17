# Projet IoT véhicule – Groupe 17

Système IoT de détection automatique des pannes d'un véhicule (châssis robot) et d'aide à la réparation.
Master 1 Intelligence Artificielle, IFRI (UAC), 2026-2027 – cours d'introduction à l'IoT.

> **État : squelette.** L'arborescence est en place, mais rien n'est encore codé.
> Les commandes ci-dessous fonctionneront au fur et à mesure que les modules seront écrits.

## Fonctionnement

```
Capteurs ──► ESP32 : lire → diagnostiquer → arrêter les moteurs si panne
                │
                └──Wi-Fi──► API FastAPI ──► Tableau de bord React
                                       └──► Alerte Telegram
```

La décision d'arrêter les moteurs est prise sur l'ESP32 : elle fonctionne même sans Internet.

## Documentation

1. [Objectifs et équipements](docs/01_objectifs_et_equipements.md)
2. [Architecture détaillée](docs/02_architecture_detaillee.md)

## Organisation du dépôt

| Dossier | Contenu | Responsables |
|---|---|---|
| `shared/` | Seuils, contrat de données et scénarios | Caleb et Ricky (seuils), Lionel |
| `firmware/` | Programme ESP32 et simulation Wokwi | Caleb, Ricky, Lionel |
| `serveur/` | API FastAPI, SQLite, alertes | Lionel |
| `simulateur/` | Envoi des scénarios à l'API | Lionel |
| `dashboard/` | Tableau de bord React | Lionel |
| `docs/` | Documentation du projet | Tous |

## Que reste-t-il à écrire ?

Chaque fichier à remplir est vide (JSON) ou contient une ligne `SQUELETTE`, à supprimer une fois le fichier codé :

```bash
find . -type f -empty -not -path './.git/*'
grep -rlE '^(#|//) SQUELETTE' . --exclude-dir=.git --exclude-dir=node_modules
```

Suivre l'ordre de construction du § 9 de l'architecture détaillée, en commençant par `shared/`.

## Lancer en local

```bash
# API (http://localhost:8000)
cd serveur && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && cp .env.example .env
uvicorn app.main:app --reload --port 8000

# Tableau de bord (http://localhost:5173), dans un autre terminal
cd dashboard && npm install && cp .env.example .env && npm run dev

# Tests
cd serveur && pytest
python3 simulateur/simulateur.py --scenario tout      # depuis la racine

# Régénérer seuils.h après toute modification de shared/seuils.json
python3 firmware/tools/generer_seuils_h.py
```

Firmware : copier `firmware/vehicule_iot/secrets.example.h` en `secrets.h`, puis ouvrir `vehicule_iot.ino` dans l'IDE Arduino.

## Règles

- **Dépôt public : aucun mot de passe, clé ou token dans Git.** Les secrets vont dans `secrets.h` et `.env`.
- Un seuil se modifie uniquement dans `shared/seuils.json`.
- Une branche par personne ou par module, fusion par pull request.
