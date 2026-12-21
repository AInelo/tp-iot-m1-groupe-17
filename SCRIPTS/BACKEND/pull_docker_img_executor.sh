#!/bin/bash
# Orchestre le déploiement distant du BACKEND : copie les fichiers nécessaires sur le serveur,
# écrit le .env.prod de l'API, prépare Mosquitto, puis démarre les conteneurs (API + courtier MQTT).
# Prérequis : le certificat du domaine existe (configure_ssl.sh lancé avant), car Mosquitto l'utilise.
set -euo pipefail

KEY_FILE="${1:?Usage: pull_docker_img_executor.sh <key.pem>}"

REQUIRED_VARS=(DOCKERHUB_USERNAME DOCKERHUB_TOKEN IP_SERVEUR USER_SERVEUR CLE_OPERATEUR CLES_APPAREILS MQTT_MOT_DE_PASSE_BACKEND MQTT_MOT_DE_PASSE_ROBOT)
for v in "${REQUIRED_VARS[@]}"; do
  : "${!v:?Variable $v non définie}"
done

IMAGE_NAME="backend-tp-iot-groupe"
NETWORK_NAME="backend-tp-iot-groupe-network"
COMPOSE_FILE="backend-tp-iot-groupe-docker-compose.prod.yml"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

SSH_OPTS=(-i "$KEY_FILE" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
REMOTE="$USER_SERVEUR@$IP_SERVEUR"
# Dérivé de USER_SERVEUR : jamais de /home/<compte> en dur.
REMOTE_DIR="/home/$USER_SERVEUR/$IMAGE_NAME"
REMOTE_ENV_FILE="$REMOTE_DIR/.env.prod.$IMAGE_NAME"

cleanup_remote() {
  ssh "${SSH_OPTS[@]}" "$REMOTE" "rm -f '$REMOTE_ENV_FILE' '$REMOTE_DIR/creation_env_prod.sh' '$REMOTE_DIR/configuration_mosquitto.sh'" || true
}
trap cleanup_remote EXIT

# Valeurs passées au shell distant, échappées pour bash (une apostrophe dans un secret ne casse rien).
exporter() {
  local nom
  for nom in "$@"; do
    printf 'export %s=%q\n' "$nom" "${!nom:-}"
  done
}

echo "Préparation de $REMOTE:$REMOTE_DIR ..."
ssh "${SSH_OPTS[@]}" "$REMOTE" "mkdir -p '$REMOTE_DIR/data' && chmod 700 '$REMOTE_DIR'"

echo "Copie des fichiers de déploiement..."
scp "${SSH_OPTS[@]}" \
  "$SCRIPT_DIR/$COMPOSE_FILE" \
  "$SCRIPT_DIR/creation_env_prod.sh" \
  "$SCRIPT_DIR/configuration_mosquitto.sh" \
  "$REMOTE:$REMOTE_DIR/"

echo "Écriture du .env.prod, configuration de Mosquitto et démarrage des conteneurs..."
{
  echo "set -euo pipefail"
  echo "export TP_IOT_DATA_DIR='$REMOTE_DIR'"
  exporter CLE_OPERATEUR CLES_APPAREILS CORS_ORIGINS MQTT_MOT_DE_PASSE_BACKEND MQTT_MOT_DE_PASSE_ROBOT \
           ROBOT_ID HORS_LIGNE_S ALERTE_RAPPEL_S TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID \
           DOCKERHUB_USERNAME DOCKERHUB_TOKEN
  cat <<'EOF'
cd "$TP_IOT_DATA_DIR"
bash creation_env_prod.sh
bash configuration_mosquitto.sh

if ! docker network inspect backend-tp-iot-groupe-network >/dev/null 2>&1; then
  docker network create backend-tp-iot-groupe-network
fi

echo "Connexion à Docker Hub..."
printf '%s' "$DOCKERHUB_TOKEN" | docker login -u "$DOCKERHUB_USERNAME" --password-stdin

# Lues par le compose de production.
export UID_DEPLOY="$(id -u)" GID_DEPLOY="$(id -g)"
docker compose -f backend-tp-iot-groupe-docker-compose.prod.yml pull
docker compose -f backend-tp-iot-groupe-docker-compose.prod.yml up -d --remove-orphans
# Mosquitto ne relit pas mots de passe et certificats tout seul.
docker restart backend-tp-iot-groupe-mosquitto >/dev/null

echo "Attente de l'API (healthcheck)..."
for i in $(seq 1 30); do
  etat="$(docker inspect -f '{{.State.Health.Status}}' backend-tp-iot-groupe-api 2>/dev/null || echo absent)"
  [ "$etat" = healthy ] && break
  sleep 2
done
docker ps --filter name=backend-tp-iot-groupe --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
if [ "$etat" != healthy ]; then
  echo "ERREUR : l'API n'est pas saine ($etat). Derniers journaux :" >&2
  docker logs --tail 50 backend-tp-iot-groupe-api >&2 || true
  exit 1
fi

docker image prune -f >/dev/null || true
EOF
} | ssh "${SSH_OPTS[@]}" "$REMOTE" bash -s

echo "Déploiement distant terminé."
