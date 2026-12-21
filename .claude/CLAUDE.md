## Projet

TP IoT, Master 1 IA (IFRI), groupe 17 : un robot ESP32 (L298N, 4 capteurs) qui détecte ses pannes,
s'arrête, et remonte ses mesures en MQTT vers une API FastAPI et un tableau de bord React.
Répondre en **français**. Vue d'ensemble : `README.md` à la racine.

## Déploiement CI/CD

Avant tout push sur `main` ou tout déploiement, lire le doc du périmètre concerné :

- `MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md` : vue d'ensemble, quel push déclenche quoi, premier
  déploiement, secrets, pièges communs. À lire en premier dès qu'un commit touche plusieurs périmètres.
- `BACKEND/AGENT_INSCTRUCTION_BACKEND_CI-CD_DEPLOY.md` : API FastAPI + Mosquitto (`BACKEND/`, `shared/`)
  → https://backend-tp-iot-groupe.totonlionel.com et MQTT TLS sur le port 8883.
- `FRONTEND/AGENT_INSCTRUCTION_FRONTEND_CI-CD_DEPLOY.md` : tableau de bord Vite (`FRONTEND/`)
  → https://tp-iot-groupe.totonlionel.com

Connexion au serveur pour les vérifications : `ssh lionel_admin_serveur` (alias déjà configuré).

Règles transverses :
- **Dépôt public.** Aucun mot de passe Wi-Fi, clé d'API, token Telegram, mot de passe MQTT ou clé SSH
  dans Git. Les secrets vont dans `.env.prod` (racine, ignoré), `BACKEND/.env`, `secrets.h`.
- Ne jamais afficher, copier ou committer les valeurs de `.env.prod`. Seuls les noms de variables
  peuvent être cités. Ne jamais lire le `.env.prod` d'un autre projet.
- Ne jamais pousser sur `main` sans demande explicite de l'utilisateur pour cette action précise :
  chaque push sur `main` déploie en production.
- Stager les fichiers un par un (`git add <fichier>`), jamais `git add -A` ou `git add .`.
- Le serveur est partagé avec d'autres projets : ne jamais arrêter, modifier ou supprimer un conteneur,
  un vhost nginx ou un dossier qui n'a pas le préfixe `backend-tp-iot-groupe` / `tp-iot-groupe`.
