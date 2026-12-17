#!/usr/bin/env bash
# Affiche les messages de l'ESP32 et permet de lui en envoyer (taper puis Entrée).
# Usage : ./moniteur.sh [port]        Quitter : Ctrl+C
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/commun.sh"
verifier_installation
PORT="$(trouver_port "${1:-}")"
info "Moniteur série sur $PORT à 115200 bauds (Ctrl+C pour quitter)"
avec_dialout "$CLI" --config-file "$CONF" monitor -p "$PORT" -c baudrate=115200
