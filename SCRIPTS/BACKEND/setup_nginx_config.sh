#!/bin/bash
# Copie NGINX/BACKEND/backend-tp-iot-groupe.totonlionel.com.conf sur le serveur, l'active et teste nginx.
set -euo pipefail

KEY="${1:?Usage: setup_nginx_config.sh <key.pem>}"
: "${USER_SERVEUR:?}"
: "${IP_SERVEUR:?}"

DOMAIN="backend-tp-iot-groupe.totonlionel.com"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
NGINX_CONF="$SCRIPT_DIR/../../NGINX/BACKEND/${DOMAIN}.conf"
SSH_OPTS=(-i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
REMOTE="${USER_SERVEUR}@${IP_SERVEUR}"

[ -f "$NGINX_CONF" ] || { echo "ERREUR : $NGINX_CONF introuvable" >&2; exit 1; }

echo "Copie de la configuration NGINX de $DOMAIN..."
scp "${SSH_OPTS[@]}" "$NGINX_CONF" "$REMOTE:/tmp/${DOMAIN}.conf"

ssh "${SSH_OPTS[@]}" "$REMOTE" bash <<EOF
set -euo pipefail
sudo mv /tmp/${DOMAIN}.conf /etc/nginx/sites-available/${DOMAIN}.conf
sudo ln -sf /etc/nginx/sites-available/${DOMAIN}.conf /etc/nginx/sites-enabled/${DOMAIN}.conf
sudo nginx -t
EOF

echo "Configuration NGINX activée pour $DOMAIN."
