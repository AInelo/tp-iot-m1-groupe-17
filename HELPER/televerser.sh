#!/usr/bin/env bash
# Compile un programme et l'envoie sur l'ESP32.
# Usage : ./televerser.sh <programme> [port]
#   programme : nom d'un dossier de croquis/ (test_clignotement, scan_wifi, test_moteurs)
#               ou chemin vers n'importe quel dossier de croquis Arduino
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/commun.sh"
verifier_installation

[ $# -ge 1 ] || { echo "Usage : $0 <programme> [port]"; echo "Programmes : $(ls "$ICI/croquis" | tr '\n' ' ')"; exit 1; }
if [ -d "$ICI/croquis/$1" ]; then CROQUIS="$ICI/croquis/$1"; else CROQUIS="$(realpath "$1")"; fi
[ -d "$CROQUIS" ] || erreur "programme introuvable : $1"
PORT="$(trouver_port "${2:-}")"

info "Compilation et envoi de $(basename "$CROQUIS") sur $PORT"
if ! avec_dialout "$CLI" --config-file "$CONF" compile --upload --fqbn "$FQBN" -p "$PORT" "$CROQUIS"; then
  alerte "Échec. Si le message parle de connexion : maintenir le bouton BOOT de l'ESP32 pendant l'envoi."
  alerte "Vérifier aussi qu'aucun moniteur série n'est ouvert (fermer ./moniteur.sh)."
  exit 1
fi
ok "programme envoyé. Pour voir ses messages : ./moniteur.sh"
