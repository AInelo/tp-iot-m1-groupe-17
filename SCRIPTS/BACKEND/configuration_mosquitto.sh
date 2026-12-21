#!/bin/bash
# Exécuté SUR le serveur (copié puis lancé par pull_docker_img_executor.sh).
# Prépare le courtier MQTT de production dans $TP_IOT_DATA_DIR/mosquitto :
#   config/mosquitto.conf  deux écoutes : 1883 (réseau Docker interne) et 8883 (TLS, public)
#   config/passwd          comptes backend-tp-iot et <ROBOT_ID>, mots de passe hachés
#   config/acl             le backend lit et écrit vehicule/# ; chaque robot seulement vehicule/<son id>/#
#   certs/                 copie du certificat Let's Encrypt du domaine du backend
# Installe aussi un hook certbot qui recopie le certificat et redémarre Mosquitto à chaque renouvellement.
# Le compte de déploiement doit avoir sudo sans mot de passe (lecture de /etc/letsencrypt).
set -euo pipefail

: "${TP_IOT_DATA_DIR:?}"
: "${MQTT_MOT_DE_PASSE_BACKEND:?}"
: "${MQTT_MOT_DE_PASSE_ROBOT:?}"
ROBOT_ID="${ROBOT_ID:-robot-17}"
DOMAIN="backend-tp-iot-groupe.totonlionel.com"
IMAGE_MOSQUITTO="eclipse-mosquitto:2.0.22"
CONTENEUR="backend-tp-iot-groupe-mosquitto"
UID_MOSQUITTO=1883   # utilisateur « mosquitto » de l'image officielle

case "$MQTT_MOT_DE_PASSE_BACKEND$MQTT_MOT_DE_PASSE_ROBOT" in
  *:*|*$'\n'*) echo "ERREUR : un mot de passe MQTT ne doit contenir ni ':' ni retour à la ligne" >&2; exit 1 ;;
esac

M="$TP_IOT_DATA_DIR/mosquitto"
sudo mkdir -p "$M/config" "$M/certs" "$M/data"

if ! sudo test -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem"; then
  echo "ERREUR : pas de certificat pour $DOMAIN (configure_ssl.sh doit passer avant)" >&2
  exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
chmod 700 "$TMP"

cat > "$TMP/mosquitto.conf" <<EOL
# Généré par SCRIPTS/BACKEND/configuration_mosquitto.sh : ne pas modifier à la main.
per_listener_settings false
allow_anonymous false
password_file /mosquitto/config/passwd
acl_file /mosquitto/config/acl
persistence true
persistence_location /mosquitto/data/
log_dest stdout
log_timestamp_format %Y-%m-%dT%H:%M:%S
connection_messages true

# Réseau Docker interne uniquement (le port n'est pas publié) : l'API s'y connecte.
listener 1883

# Public, chiffré : l'ESP32 et le robot virtuel s'y connectent.
listener 8883
certfile /mosquitto/certs/fullchain.pem
keyfile /mosquitto/certs/privkey.pem
EOL

cat > "$TMP/acl" <<EOL
# Le backend voit et commande tous les véhicules.
user backend-tp-iot
topic readwrite vehicule/#

# Chaque robot (identifiant MQTT = device_id) n'accède qu'à ses propres sujets.
pattern readwrite vehicule/%u/#
EOL

# Fichier en clair le temps du hachage seulement (dossier privé, chmod 600), puis haché sur place.
umask 077
printf 'backend-tp-iot:%s\n%s:%s\n' "$MQTT_MOT_DE_PASSE_BACKEND" "$ROBOT_ID" "$MQTT_MOT_DE_PASSE_ROBOT" > "$TMP/passwd"
docker run --rm --user "$(id -u):$(id -g)" -v "$TMP:/travail" "$IMAGE_MOSQUITTO" mosquitto_passwd -U /travail/passwd

sudo install -m 600 "$TMP/mosquitto.conf" "$M/config/mosquitto.conf"
sudo install -m 600 "$TMP/acl" "$M/config/acl"
sudo install -m 600 "$TMP/passwd" "$M/config/passwd"
sudo install -m 644 "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" "$M/certs/fullchain.pem"
sudo install -m 600 "/etc/letsencrypt/live/$DOMAIN/privkey.pem" "$M/certs/privkey.pem"
sudo chown -R "$UID_MOSQUITTO:$UID_MOSQUITTO" "$M"
sudo chmod 700 "$M/config" "$M/certs"

# Renouvellement du certificat (certbot, tous les ~60 jours) : recopie et redémarrage de Mosquitto.
HOOK="/etc/letsencrypt/renewal-hooks/deploy/backend-tp-iot-groupe-mosquitto.sh"
cat > "$TMP/hook" <<EOL
#!/bin/sh
# Installé par SCRIPTS/BACKEND/configuration_mosquitto.sh (projet tp-iot-m1-groupe-17).
case "\$RENEWED_LINEAGE" in
  */$DOMAIN) ;;
  *) exit 0 ;;
esac
install -m 644 -o $UID_MOSQUITTO -g $UID_MOSQUITTO "\$RENEWED_LINEAGE/fullchain.pem" "$M/certs/fullchain.pem"
install -m 600 -o $UID_MOSQUITTO -g $UID_MOSQUITTO "\$RENEWED_LINEAGE/privkey.pem" "$M/certs/privkey.pem"
docker restart $CONTENEUR >/dev/null 2>&1 || true
EOL
sudo mkdir -p "$(dirname "$HOOK")"
sudo install -m 755 "$TMP/hook" "$HOOK"

echo "Configuration Mosquitto prête (comptes : backend-tp-iot, $ROBOT_ID)."
