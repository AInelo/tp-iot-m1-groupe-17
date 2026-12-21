#!/bin/bash
# Teste la configuration NGINX puis la recharge (sans coupure pour les autres sites).
set -euo pipefail

KEY="${1:?Usage: reload_nginx.sh <key.pem>}"
: "${USER_SERVEUR:?}"
: "${IP_SERVEUR:?}"

SSH_OPTS=(-i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
REMOTE="${USER_SERVEUR}@${IP_SERVEUR}"

echo "Test de la configuration NGINX..."
ssh "${SSH_OPTS[@]}" "$REMOTE" "sudo nginx -t"
echo "Reload de NGINX..."
ssh "${SSH_OPTS[@]}" "$REMOTE" "sudo systemctl reload nginx"
echo "NGINX rechargé : le tableau de bord est servi sur https://tp-iot-groupe.totonlionel.com"
