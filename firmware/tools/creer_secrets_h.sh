#!/usr/bin/env bash
# Crée firmware/vehicule_iot/secrets.h (ignoré par Git) sans rien afficher de secret.
#   - points d'accès Wi-Fi : passés en arguments, par paires « SSID » « mot de passe »
#   - mot de passe MQTT du robot : lu dans MQTT_MOT_DE_PASSE_ROBOT du .env.prod (racine du dépôt)
# Usage : firmware/tools/creer_secrets_h.sh "SSID 1" "mdp 1" ["SSID 2" "mdp 2" ...]
set -euo pipefail

RACINE="$(cd "$(dirname "$0")/../.." && pwd)"
SORTIE="$RACINE/firmware/vehicule_iot/secrets.h"
ENV_PROD="$RACINE/.env.prod"

[ $# -ge 2 ] && [ $(($# % 2)) -eq 0 ] || { echo "Usage : $0 \"SSID\" \"mot de passe\" [...]" >&2; exit 1; }

# Chaîne C : échappe \ et "
c() { local s="${1//\\/\\\\}"; printf '"%s"' "${s//\"/\\\"}"; }

MQTT_MDP=""
if [ -f "$ENV_PROD" ]; then
  MQTT_MDP="$(grep -m1 '^MQTT_MOT_DE_PASSE_ROBOT=' "$ENV_PROD" | cut -d= -f2- || true)"
fi
if [ -z "$MQTT_MDP" ]; then
  echo "ATTENTION : MQTT_MOT_DE_PASSE_ROBOT introuvable dans $ENV_PROD : le serveur refusera le robot." >&2
  MQTT_MDP="A_REMPLIR_DEPUIS_ENV_PROD"
fi

umask 077
{
  echo "// Secrets du robot : IGNORÉ par Git (dépôt public). Généré par firmware/tools/creer_secrets_h.sh"
  echo "#pragma once"
  echo
  echo "struct ReseauWifi {"
  echo "  const char* ssid;"
  echo "  const char* motDePasse;"
  echo "};"
  echo
  echo "// Points d'accès essayés au démarrage : le plus fort signal parmi ceux présents est choisi."
  echo "static const ReseauWifi RESEAUX_WIFI[] = {"
  while [ $# -gt 0 ]; do echo "  {$(c "$1"), $(c "$2")},"; shift 2; done
  echo "};"
  echo
  echo "#define MQTT_MOT_DE_PASSE $(c "$MQTT_MDP")"
} > "$SORTIE"
chmod 600 "$SORTIE"
git -C "$RACINE" check-ignore -q "$SORTIE" || { echo "ERREUR : secrets.h n'est pas ignoré par Git !" >&2; rm -f "$SORTIE"; exit 1; }
echo "secrets.h créé ($(( $(grep -c '^  {' "$SORTIE") )) réseau(x) Wi-Fi, mot de passe MQTT $( [ "$MQTT_MDP" = A_REMPLIR_DEPUIS_ENV_PROD ] && echo MANQUANT || echo présent ))."
