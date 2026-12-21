#!/bin/bash
# Construit le tableau de bord (FRONTEND/, Vite) puis l'envoie sur le serveur par rsync.
#   FRONTEND/dist -> /var/www/tp-iot-groupe/tp-iot-groupe.totonlionel.com
# Usage: build.sh <key.pem>
set -euo pipefail

# Chemin absolu tout de suite : le script fait `cd` vers FRONTEND/ ensuite.
KEY="$(cd "$(dirname "${1:?Usage: build.sh <key.pem>}")" && pwd)/$(basename "$1")"
: "${USER_SERVEUR:?}"
: "${IP_SERVEUR:?}"
# URL du BACKEND figée dans le bundle au moment du build (sans /api).
: "${VITE_API_URL:?}"
export VITE_API_URL

ALL_FRONTEND_FOLDERS="tp-iot-groupe"
DOMAIN="tp-iot-groupe.totonlionel.com"
REMOTE_WWW="/var/www/$ALL_FRONTEND_FOLDERS/$DOMAIN"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR/../../FRONTEND"

SSH_OPTS=(-i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
REMOTE="${USER_SERVEUR}@${IP_SERVEUR}"

echo "Installation des dépendances (pnpm)..."
pnpm install --frozen-lockfile

echo "Build du tableau de bord (API : $VITE_API_URL)..."
pnpm build
[ -f dist/index.html ] || { echo "ERREUR : dist/index.html absent après le build" >&2; exit 1; }

echo "Préparation du dossier distant $REMOTE_WWW..."
ssh "${SSH_OPTS[@]}" "$REMOTE" "sudo mkdir -p '$REMOTE_WWW' && sudo chown -R ${USER_SERVEUR}:${USER_SERVEUR} '/var/www/$ALL_FRONTEND_FOLDERS'"

echo "Upload de $DOMAIN..."
rsync -az --delete -e "ssh ${SSH_OPTS[*]}" dist/ "$REMOTE:$REMOTE_WWW/"

echo "Déploiement des fichiers terminé."
