#!/bin/bash
# Copie NGINX/FRONTEND/tp-iot-groupe.totonlionel.com.conf sur le serveur et l'active.
set -euo pipefail

KEY="${1:?Usage: deploy_config.sh <key.pem>}"
: "${USER_SERVEUR:?}"
: "${IP_SERVEUR:?}"

DOMAIN="tp-iot-groupe.totonlionel.com"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
NGINX_CONF="$SCRIPT_DIR/../../NGINX/FRONTEND/${DOMAIN}.conf"
SSH_OPTS=(-i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
REMOTE="${USER_SERVEUR}@${IP_SERVEUR}"

[ -f "$NGINX_CONF" ] || { echo "ERREUR : $NGINX_CONF introuvable" >&2; exit 1; }

echo "Copie de la configuration NGINX de $DOMAIN..."
scp "${SSH_OPTS[@]}" "$NGINX_CONF" "$REMOTE:/tmp/${DOMAIN}.conf"

# Remplacement en place (mv écrase) : le vhost n'est jamais absent, même si une étape échoue.
ssh "${SSH_OPTS[@]}" "$REMOTE" bash <<EOF
set -euo pipefail
sudo mv /tmp/${DOMAIN}.conf /etc/nginx/sites-available/${DOMAIN}.conf
sudo ln -sf /etc/nginx/sites-available/${DOMAIN}.conf /etc/nginx/sites-enabled/${DOMAIN}.conf
EOF

echo "Configuration NGINX copiée et activée pour $DOMAIN."
