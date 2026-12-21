#!/bin/bash
# Exécuté SUR le serveur (copié puis lancé par pull_docker_img_executor.sh).
# Écrit $TP_IOT_DATA_DIR/.env.prod.backend-tp-iot-groupe (chmod 600), lu par le conteneur de l'API,
# à partir des variables déjà exportées dans l'environnement. Nom namespacé : le serveur héberge
# d'autres projets sous le même compte de déploiement.
set -euo pipefail

: "${TP_IOT_DATA_DIR:?}"
: "${CLE_OPERATEUR:?}"
: "${CLES_APPAREILS:?}"
: "${MQTT_MOT_DE_PASSE_BACKEND:?}"

ENV_FILE="$TP_IOT_DATA_DIR/.env.prod.backend-tp-iot-groupe"

umask 077
cat <<EOL > "$ENV_FILE"
BASE_DE_DONNEES=/data/vehicule.db
CORS_ORIGINS=${CORS_ORIGINS:-https://tp-iot-groupe.totonlionel.com}
CLES_APPAREILS=$CLES_APPAREILS
CLE_OPERATEUR=$CLE_OPERATEUR
MQTT_ACTIF=1
MQTT_HOTE=backend-tp-iot-groupe-mosquitto
MQTT_PORT=1883
MQTT_UTILISATEUR=backend-tp-iot
MQTT_MOT_DE_PASSE=$MQTT_MOT_DE_PASSE_BACKEND
HORS_LIGNE_S=${HORS_LIGNE_S:-20}
ALERTE_RAPPEL_S=${ALERTE_RAPPEL_S:-300}
TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN:-}
TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID:-}
EOL

chmod 600 "$ENV_FILE"
echo "Fichier .env.prod.backend-tp-iot-groupe écrit sur le serveur."
