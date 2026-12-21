#!/bin/bash
# Obtient le certificat Let's Encrypt de tp-iot-groupe.totonlionel.com s'il n'existe pas.
# En mode standalone, nginx est arrêté le temps du challenge (première émission seulement).
set -euo pipefail

KEY="${1:?Usage: configure_ssl.sh <key.pem>}"
: "${USER_SERVEUR:?}"
: "${IP_SERVEUR:?}"
: "${CERTBOT_EMAIL:?}"

DOMAIN="tp-iot-groupe.totonlionel.com"
SSH_OPTS=(-i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
REMOTE="${USER_SERVEUR}@${IP_SERVEUR}"

echo "Vérification du certificat SSL pour $DOMAIN sur le serveur..."
ssh "${SSH_OPTS[@]}" "$REMOTE" bash <<EOF
set -euo pipefail
if sudo test -f /etc/letsencrypt/live/$DOMAIN/fullchain.pem; then
  echo "Certificat SSL présent pour $DOMAIN. Pas de création nécessaire."
else
  echo "Pas de certificat SSL pour $DOMAIN. Lancement de certbot..."
  sudo systemctl stop nginx
  rc=0
  sudo certbot certonly --standalone -d $DOMAIN --non-interactive --agree-tos -m '$CERTBOT_EMAIL' || rc=\$?
  sudo systemctl start nginx
  exit \$rc
fi
EOF

echo "Script SSL terminé pour $DOMAIN."
