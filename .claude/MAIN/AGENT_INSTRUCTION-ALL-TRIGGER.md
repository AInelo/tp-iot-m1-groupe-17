# Instructions agent : orchestrer le déploiement du véhicule IoT (tous périmètres)

Ce document donne la vue d'ensemble : quel push déclenche quoi, l'ordre du premier déploiement et
ce qui doit être vrai avant de pousser. Le détail de chaque périmètre est dans son document dédié
(BACKEND, FRONTEND), à lire en complément.

| Service | Adresse publique | Sur le serveur |
|---|---|---|
| Tableau de bord | https://tp-iot-groupe.totonlionel.com | `/var/www/tp-iot-groupe/tp-iot-groupe.totonlionel.com` (nginx) |
| API | https://backend-tp-iot-groupe.totonlionel.com/api/… | conteneur `backend-tp-iot-groupe-api`, `127.0.0.1:8017` |
| Courtier MQTT | `backend-tp-iot-groupe.totonlionel.com:8883` (TLS) | conteneur `backend-tp-iot-groupe-mosquitto` |

## 0. Un dépôt, trois workflows

Tout vit dans `main`. Chaque workflow est filtré par chemin (`paths:`) :

| Changement | Workflow déclenché | Doc |
|---|---|---|
| `BACKEND/**`, `shared/**`, `.dockerignore`, `SCRIPTS/BACKEND/**`, `NGINX/BACKEND/…conf` | `backend-ci.yml` (« Backend CI/CD ») : tests puis déploiement | BACKEND |
| `FRONTEND/**`, `SCRIPTS/FRONTEND/**`, `NGINX/FRONTEND/…conf` | `frontend-ci.yml` (« Deploy tp-iot-groupe.totonlionel.com (frontend) to VPS ») | FRONTEND |
| tout push, toute branche, toute PR | `tests.yml` (« tests ») : pytest, headers du firmware, build du FRONTEND | — |

Points qui surprennent :
- `shared/` (seuils, limites, scénarios) est embarqué dans l'image du BACKEND : le modifier
  **redéploie l'API**. Le FRONTEND ne le lit pas : il interroge l'API (`/api/limites`, `/api/seuils`).
- Un commit qui touche plusieurs périmètres lance plusieurs workflows en parallèle. Toujours vérifier
  avant de pousser : `git status --short`, puis `git diff --stat origin/main..HEAD`.
- Aucune revue, aucune PR obligatoire, `main` n'est pas protégée (choix de l'utilisateur) :
  **chaque push sur `main` déploie en production**, y compris celui d'un autre membre du groupe.
- `HELPER/`, `EMULATION/`, `SIMULATION/`, `firmware/`, `docs/` ne déclenchent aucun déploiement.
- Les deux workflows de déploiement ont un `workflow_dispatch` : relance manuelle possible avec
  `gh workflow run "Backend CI/CD"` ou `gh workflow run frontend-ci.yml`.

## 1. Ordre du premier déploiement

1. **Secrets** poussés (§2), contrôlés avec `gh secret list`.
2. **Backend** (`backend-ci.yml`) : certificat du domaine API, réseau Docker
   `backend-tp-iot-groupe-network`, API + Mosquitto. La base SQLite se crée toute seule au démarrage.
3. **Frontend** (`frontend-ci.yml`) : indépendant, mais n'affiche des données que si l'API répond.

Un seul push qui contient tout lance les deux en parallèle. C'est sans risque : ils ne partagent ni
domaine, ni certificat, ni fichier. Entre chaque étape, faire la vérification du doc concerné.

## 2. Prérequis bloquants (avant le tout premier push)

- **`.env.prod` rempli à la racine**, à partir de `.env.prod.example`. L'utilisateur le remplit
  lui-même : les valeurs serveur et Docker Hub sont celles des autres projets du même serveur.
  Ne jamais les lire ni les recopier dans le chat, un doc ou un commit.
- **Secrets GitHub poussés** avec `./push_secret_to_github.sh`, puis contrôlés avec `gh secret list`.
  Noms attendus (12) : `IP_SERVEUR`, `USER_SERVEUR`, `SSH_SERVEUR`, `CERTBOT_EMAIL`,
  `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `CLE_OPERATEUR`, `CLES_APPAREILS`,
  `MQTT_MOT_DE_PASSE_BACKEND`, `MQTT_MOT_DE_PASSE_ROBOT`, et facultativement `TELEGRAM_BOT_TOKEN`,
  `TELEGRAM_CHAT_ID` (sans eux, les alertes sont seulement journalisées). Tout autre nom est parasite :
  `gh secret delete <nom>` (avec l'accord de l'utilisateur).
- **Dépôt public** : un secret de dépôt est lisible par tout workflow d'une branche poussée par un
  collaborateur ayant l'accès en écriture. C'est un choix assumé de l'utilisateur (même modèle que ses
  autres projets). Ne pas le modifier sans demande.
- **DNS** : `tp-iot-groupe.totonlionel.com` et `backend-tp-iot-groupe.totonlionel.com` pointent vers
  le serveur (vérifié : A → l'IP du serveur). Sinon certbot échoue.
- **`gh` authentifié** sur le compte propriétaire du dépôt (`gh auth status`).
- **Build et tests locaux verts** (§1 des docs BACKEND et FRONTEND).

## 3. Ce qui n'est PAS automatique

- Le **firmware de l'ESP32** : il se compile et se téléverse depuis un PC (`HELPER/`, `firmware/`).
  Pour la production, il se connecte à `backend-tp-iot-groupe.totonlionel.com:8883` en TLS
  (`WiFiClientSecure` + certificat racine ISRG Root X1), identifiant `robot-17`, mot de passe
  `MQTT_MOT_DE_PASSE_ROBOT` dans `secrets.h` (jamais dans Git).
- La **clé opérateur** se saisit dans la page Paramètres du tableau de bord, par chaque utilisateur.
- Les **sauvegardes** de la base SQLite (`~/backend-tp-iot-groupe/data/vehicule.db` du compte de
  déploiement) : aucune n'est prévue.

## 4. Accès serveur pour les vérifications

```bash
ssh lionel_admin_serveur "<commande>"
```

L'alias existe déjà dans `~/.ssh/config`. Ce compte n'est **pas** celui de la CI (`USER_SERVEUR`) :
- il voit les conteneurs (`docker ps`, `docker logs`, `docker inspect`) ;
- son `sudo` demande un mot de passe : `sudo nginx -t`, `ls /etc/letsencrypt/live` ou la lecture
  du dossier de données du compte de déploiement échouent en non interactif. Ces contrôles-là
  passent par les logs du workflow (étapes « Configuration nginx », « Reload nginx »).

Le déploiement passe toujours par la CI. L'accès SSH sert à vérifier, jamais à corriger à la main
sans accord de l'utilisateur.

## 5. Protocole avant tout push

1. `git status --short` : lire la liste en entier, repérer les fichiers non voulus.
2. Identifier les périmètres touchés (tableau §0) et ouvrir leur doc.
3. Faire les vérifications propres au périmètre (tests, build local, `bash -n` des scripts).
4. Vérifier qu'aucun secret n'est stagé : `git diff --cached | grep -iE 'token|password|mot_de_passe|BEGIN .*PRIVATE'`
   ne doit rien montrer d'autre que des noms de variables.
5. Stager fichier par fichier : `git add <fichier>`. Revérifier `git status --short`.
6. Commit avec les lignes d'attribution demandées par la session en cours.
7. `git push origin main` **seulement sur demande explicite**.
8. Suivre les runs : `gh run list --branch main --limit 6`, puis `gh run watch <id> --exit-status`.
   En cas d'échec : `gh run view <id> --log-failed`.

Un run vert ne prouve pas que le service tourne : faire la vérification réelle (§7 et docs).

## 6. Ports et noms sur le serveur partagé

Le serveur héberge beaucoup d'autres projets (Barboza, LASMOUAC, AGBAZA, Step By Step,
fiscpredict…). Ce projet n'utilise que :

| Ressource | Valeur |
|---|---|
| Port API (hôte) | `127.0.0.1:8017` |
| Port MQTT TLS (hôte, public) | `8883` |
| Conteneurs | `backend-tp-iot-groupe-api`, `backend-tp-iot-groupe-mosquitto` |
| Projet compose / réseau | `backend-tp-iot-groupe` / `backend-tp-iot-groupe-network` |
| Données | `/home/<USER_SERVEUR>/backend-tp-iot-groupe/` |
| Site statique | `/var/www/tp-iot-groupe/` |
| Vhosts nginx | `tp-iot-groupe.totonlionel.com.conf`, `backend-tp-iot-groupe.totonlionel.com.conf` |
| Hook certbot | `/etc/letsencrypt/renewal-hooks/deploy/backend-tp-iot-groupe-mosquitto.sh` |

Avant de changer un port : `ssh lionel_admin_serveur "docker ps --format '{{.Names}}\t{{.Ports}}'"`
et `ss -ltn`. Ne jamais réutiliser un port d'un autre projet.

**Pare-feu : le serveur utilise ufw + ufw-docker.** Contrairement à un Docker standard, un port
publié par Docker n'est **pas** ouvert sur Internet tant qu'ufw ne l'autorise pas (8600, 6000, 8000…
des autres projets sont aussi fermés de l'extérieur : seuls 22, 80 et 443 le sont). Pour le MQTT,
il faut une règle de routage sur le port du conteneur, qui survit à sa recréation :

```bash
sudo ufw route allow proto tcp from any to any port 8883 comment 'tp-iot MQTT TLS'
```

C'est une modification de sécurité du serveur partagé : uniquement avec l'accord explicite de
l'utilisateur. Contrôle depuis l'extérieur : `nc -zv -w5 backend-tp-iot-groupe.totonlionel.com 8883`.

**SSH depuis GitHub Actions : délais d'attente aléatoires.** Certains runners (adresses IP Azure)
n'atteignent pas le port 22 (« Connection timed out ») alors que d'autres passent : le serveur
(fail2ban actif) ou l'hébergeur filtre certaines adresses. Relancer : `gh run rerun <id> --failed`
ou `gh workflow run <workflow>` ; un nouveau runner a une autre adresse.

Certbot en mode `standalone` arrête nginx, donc **tous les sites du serveur**, pendant quelques
secondes à la première émission de chaque domaine. Les exécutions suivantes détectent le certificat
et ne touchent pas nginx.

## 7. Vérification finale groupée

```bash
gh run list --branch main --limit 4
ssh lionel_admin_serveur "docker ps --filter name=backend-tp-iot-groupe --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'"
curl -s -o /dev/null -w 'frontend -> HTTP %{http_code}\n' https://tp-iot-groupe.totonlionel.com/
curl -s -w '\nbackend  -> HTTP %{http_code}\n' https://backend-tp-iot-groupe.totonlionel.com/api/health
openssl s_client -connect backend-tp-iot-groupe.totonlionel.com:8883 -servername backend-tp-iot-groupe.totonlionel.com </dev/null 2>/dev/null | grep -E 'subject=|Verify return code'
```

Attendu : runs `success`, deux conteneurs `Up` (API `(healthy)`), `200` et `200`
avec `{"ok":true,"mqtt":true,…}`, certificat du domaine avec `Verify return code: 0 (ok)`.

Test de bout en bout sans matériel (mot de passe du robot fourni par l'utilisateur dans son shell,
jamais dans le chat) : voir §5 du doc BACKEND.
