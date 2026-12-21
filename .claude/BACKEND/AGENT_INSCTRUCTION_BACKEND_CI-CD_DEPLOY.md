# Instructions agent : push, suivi et vérification du déploiement BACKEND

Périmètre : `BACKEND/` (FastAPI, paho-mqtt, SQLite) et `shared/` (contrat, seuils, limites, embarqués
dans l'image), plus le courtier Mosquitto de production. Workflow : `.github/workflows/backend-ci.yml`
(« Backend CI/CD »). Doc transverse à lire avant : [`../MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md`](../MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md).

## 0. Ce que fait le pipeline

Déclencheur : push sur `main` touchant `BACKEND/**`, `shared/**`, `.dockerignore`,
`SCRIPTS/BACKEND/**`, `NGINX/BACKEND/backend-tp-iot-groupe.totonlionel.com.conf` ou le workflow, ou
lancement manuel (`gh workflow run "Backend CI/CD"`). Deux jobs :

**`tests`** : `pip install -r requirements-dev.txt`, puis `pytest -q`. Un échec bloque le déploiement.

**`deploy`** (`needs: tests`), étapes dans cet ordre :

1. `SCRIPTS/BACKEND/build_push_docker_img.sh` : `docker compose build` avec
   `BACKEND/backend-tp-iot-groupe-docker-compose.build.yml`. Le contexte est la **racine du dépôt**
   (`context: ..`), car l'image embarque `shared/`. `.dockerignore` (liste blanche) n'envoie que
   `BACKEND/requirements.txt`, `BACKEND/app/` et `shared/`. Tag
   `$DOCKERHUB_USERNAME/backend-tp-iot-groupe:latest`, puis push sur Docker Hub.
2. `SCRIPTS/BACKEND/configure_ssl.sh key.pem` : certbot `standalone` pour
   `backend-tp-iot-groupe.totonlionel.com` si le certificat n'existe pas (sinon, rien).
   **Avant l'exécuteur**, car Mosquitto a besoin du certificat pour le port 8883.
3. `SCRIPTS/BACKEND/pull_docker_img_executor.sh key.pem` : vérifie les variables, copie dans
   `/home/$USER_SERVEUR/backend-tp-iot-groupe/` le compose prod, `creation_env_prod.sh` et
   `configuration_mosquitto.sh`, puis exécute en SSH (`set -euo pipefail`, valeurs échappées avec `%q`) :
   - `creation_env_prod.sh` : écrit `.env.prod.backend-tp-iot-groupe` (chmod 600) ;
   - `configuration_mosquitto.sh` (avec `sudo`) : `mosquitto.conf`, `acl`, `passwd` (haché avec
     `mosquitto_passwd -U`), copie du certificat dans `mosquitto/certs/`, hook de renouvellement certbot ;
   - création du réseau `backend-tp-iot-groupe-network` s'il manque, `docker login` ;
   - `docker compose pull` puis `up -d --remove-orphans`, puis redémarrage de Mosquitto (relecture des
     mots de passe et du certificat) ;
   - attente du healthcheck de l'API (60 s au plus). En cas d'échec : `docker logs` affiché, étape en échec ;
   - `docker image prune -f`.

   Un `trap` supprime ensuite le `.env.prod.backend-tp-iot-groupe` et les deux scripts du serveur.
4. `SCRIPTS/BACKEND/setup_nginx_config.sh key.pem` : copie du vhost dans `sites-available`, lien dans
   `sites-enabled`, `sudo nginx -t`.
5. `SCRIPTS/BACKEND/reload_nginx.sh key.pem` : `nginx -t` puis `systemctl reload nginx`.
6. Vérification publique : `curl -f https://backend-tp-iot-groupe.totonlionel.com/api/health`
   (10 essais).
7. Nettoyage de `key.pem` (`if: always()`).

**Compose de production** : `SCRIPTS/BACKEND/backend-tp-iot-groupe-docker-compose.prod.yml`, écrit en
brut avec ses variables (`DOCKERHUB_USERNAME`, `TP_IOT_DATA_DIR`, `UID_DEPLOY`, `GID_DEPLOY`, exportées
par l'exécuteur). Il est recopié à chaque run : aucune copie à synchroniser à la main.

| Conteneur | Image | Ports hôte | Volumes (sous `/home/$USER_SERVEUR/backend-tp-iot-groupe/`) |
|---|---|---|---|
| `backend-tp-iot-groupe-api` | `$DOCKERHUB_USERNAME/backend-tp-iot-groupe:latest` | `127.0.0.1:8017` | `data/` → `/data` (`vehicule.db`) |
| `backend-tp-iot-groupe-mosquitto` | `eclipse-mosquitto:2.0.22` | `8883` (TLS, public) | `mosquitto/{config,certs,data}` |

Le port MQTT 1883 (sans TLS) n'existe que dans le réseau Docker : l'API s'y connecte avec le compte
`backend-tp-iot` (`MQTT_HOTE=backend-tp-iot-groupe-mosquitto`). Il n'est pas publié.

Variables de l'API en production (écrites par `creation_env_prod.sh`) : `BASE_DE_DONNEES=/data/vehicule.db`,
`CORS_ORIGINS` (valeur du workflow : `https://tp-iot-groupe.totonlionel.com`), `CLES_APPAREILS`,
`CLE_OPERATEUR`, `MQTT_*`, `HORS_LIGNE_S`, `ALERTE_RAPPEL_S`, `TELEGRAM_*`.

Comptes MQTT et ACL :

| Compte | Mot de passe (secret) | Droits |
|---|---|---|
| `backend-tp-iot` | `MQTT_MOT_DE_PASSE_BACKEND` | `vehicule/#` en lecture et écriture |
| `robot-17` (`ROBOT_ID` du workflow) | `MQTT_MOT_DE_PASSE_ROBOT` | `vehicule/robot-17/#` seulement |

## 1. Avant de committer : tests et image en local

```bash
cd BACKEND
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -q
docker compose -f backend-tp-iot-groupe-docker-compose.build.yml build
bash -n ../SCRIPTS/BACKEND/*.sh
```

Si une dépendance change, la mettre dans `requirements.txt` (production) ou `requirements-dev.txt`
(tests). L'image n'installe que `requirements.txt`.

## 2. Commit et push

Suivre le protocole du §5 de `MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md`. Stager uniquement les fichiers
voulus. Pousser seulement sur demande explicite.

## 3. Suivre le run

```bash
gh run list --branch main --workflow "Backend CI/CD" --limit 3
gh run watch <run-id> --exit-status
gh run view <run-id> --log-failed        # en cas d'échec
gh run rerun <run-id> --failed           # relancer les jobs en échec du même commit
```

## 4. Vérification sur le serveur (obligatoire, même après un run vert)

```bash
ssh lionel_admin_serveur "docker ps --filter name=backend-tp-iot-groupe --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.CreatedAt}}'"
```

Attendu : les deux conteneurs `Up`, l'API `(healthy)`, une date de création proche du run
(Mosquitto peut être plus ancien : il ne change que si sa configuration change, mais il est redémarré).

```bash
ssh lionel_admin_serveur "docker logs backend-tp-iot-groupe-api --tail 30 2>&1"
ssh lionel_admin_serveur "docker logs backend-tp-iot-groupe-mosquitto --tail 30 2>&1"
```

Attendu côté API : `MQTT connecté à backend-tp-iot-groupe-mosquitto:1883`. Côté Mosquitto : la
connexion de `backend-vehicule` avec `u'backend-tp-iot'`. `Connexion MQTT refusée : Not authorized`
signifie que `MQTT_MOT_DE_PASSE_BACKEND` a changé sans redéploiement complet : relancer le workflow.

Tests publics :

```bash
curl -s -w '\nHTTP:%{http_code}\n' https://backend-tp-iot-groupe.totonlionel.com/api/health
curl -s https://backend-tp-iot-groupe.totonlionel.com/api/limites | head -c 200; echo
curl -s -o /dev/null -w 'commande sans clé -> %{http_code} (attendu 401)\n' -X POST \
  -H 'Content-Type: application/json' -d '{"device_id":"robot-17","action":"stop"}' \
  https://backend-tp-iot-groupe.totonlionel.com/api/commandes
openssl s_client -connect backend-tp-iot-groupe.totonlionel.com:8883 \
  -servername backend-tp-iot-groupe.totonlionel.com </dev/null 2>/dev/null | grep -E 'subject=|Verify return code'
```

Attendu : `{"ok":true,"mqtt":true,"mqtt_actif":true}` en `200`, le JSON des limites, `401`, et
`Verify return code: 0 (ok)`. `"mqtt":false` : l'API tourne mais n'atteint pas le courtier (logs).

## 5. Test de bout en bout sans matériel

Le robot virtuel sait parler au courtier de production. L'utilisateur lance lui-même, dans son
terminal, avec le mot de passe de `.env.prod` (ne jamais le demander dans le chat) :

```bash
cd EMULATION
read -rs MQTT_MOT_DE_PASSE_ROBOT && export MQTT_MOT_DE_PASSE_ROBOT
python robot_virtuel.py --hote backend-tp-iot-groupe.totonlionel.com --port 8883 --tls
```

Puis vérifier que les mesures arrivent :

```bash
curl -s https://backend-tp-iot-groupe.totonlionel.com/api/etat | head -c 300; echo
```

Attendu : `"en_ligne":true`, `"source":"emulation"`, et le tableau de bord
https://tp-iot-groupe.totonlionel.com qui affiche les mesures en direct.

## 6. Pièges connus

- **Ordre SSL → exécuteur.** `configuration_mosquitto.sh` échoue si le certificat n'existe pas encore.
  Ne pas déplacer `configure_ssl.sh` après l'exécuteur.
- **Renouvellement du certificat.** Mosquitto utilise une *copie* du certificat. Le hook
  `/etc/letsencrypt/renewal-hooks/deploy/backend-tp-iot-groupe-mosquitto.sh` la met à jour et redémarre
  Mosquitto à chaque renouvellement. Sans ce hook, le MQTT TLS expirerait au bout de 90 jours alors
  que l'HTTPS continuerait de marcher. Chaque déploiement réinstalle le hook et recopie le certificat.
- **Le compte de déploiement doit avoir `sudo` sans mot de passe** (certbot, nginx, lecture de
  `/etc/letsencrypt`, droits de `mosquitto/`). C'est déjà le cas pour les autres projets du serveur.
- **Mots de passe MQTT** : ni `:` ni retour à la ligne (format du fichier `passwd`).
  `configuration_mosquitto.sh` refuse sinon.
- **Changer un mot de passe MQTT** : mettre à jour `.env.prod`, relancer `push_secret_to_github.sh`,
  puis relancer le workflow. Pour le robot, recompiler aussi le firmware avec le nouveau `secrets.h`.
- **Le `.env.prod.backend-tp-iot-groupe` n'existe sur le serveur que pendant le run.** Un
  `docker compose up` relancé à la main échouera (fichier `env_file` absent). Toujours passer par la CI.
  Un simple `docker restart backend-tp-iot-groupe-api` fonctionne, lui.
- **SQLite** : un seul conteneur API doit écrire dans `data/vehicule.db`. Ne jamais lancer deux
  instances. La base n'est pas sauvegardée.
- **CORS** : si le tableau de bord n'arrive pas à appeler l'API alors que `curl` fonctionne, vérifier
  `CORS_ORIGINS` dans le workflow (`https://tp-iot-groupe.totonlionel.com`, sans `/` final). nginx
  n'ajoute aucun en-tête CORS : c'est voulu.
- **Port 8883 et ufw-docker** : sur ce serveur, ufw filtre aussi les ports publiés par Docker. Sans la
  règle `sudo ufw route allow proto tcp from any to any port 8883` (accord de l'utilisateur requis),
  le MQTT TLS marche sur le serveur mais pas depuis Internet (voir MAIN §6).

## 7. Actions qui demandent une autorisation explicite

- Pousser sur `main`.
- Changer ou supprimer un secret GitHub (`gh secret set`, `gh secret delete`).
- Supprimer `data/vehicule.db` ou le dossier `backend-tp-iot-groupe/` sur le serveur.
- `docker compose down`, `docker rm`, ou toute action sur un conteneur d'un autre projet.
- Toute modification de `/etc/nginx/` ou `/etc/letsencrypt/` hors pipeline.
