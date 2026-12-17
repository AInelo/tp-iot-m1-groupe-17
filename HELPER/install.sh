#!/usr/bin/env bash
# Installe tout le nécessaire pour programmer l'ESP32 sous Linux, sans l'IDE Arduino.
# Usage : ./install.sh        (relançable sans risque : ce qui est déjà installé est sauté)
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/commun.sh"

info "1/6 Vérifications"
[ "$(uname -s)" = Linux ] || erreur "ce script est prévu pour Linux"
case "$(uname -m)" in
  x86_64)        ARCHIVE=Linux_64bit ;;
  aarch64|arm64) ARCHIVE=Linux_ARM64 ;;
  armv7l)        ARCHIVE=Linux_ARMv7 ;;
  *) erreur "processeur non pris en charge : $(uname -m)" ;;
esac
command -v curl >/dev/null || erreur "curl manquant : sudo apt install curl"
command -v tar  >/dev/null || erreur "tar manquant : sudo apt install tar"
LIBRE_GO=$(( $(df -Pk "$ICI" | awk 'NR==2 {print $4}') / 1024 / 1024 ))
if [ ! -d "$OUTILS/arduino/data/packages/esp32" ] && [ "$LIBRE_GO" -lt 6 ] && [ "${FORCER:-0}" != 1 ]; then
  erreur "il faut environ 6 Go libres, il en reste ${LIBRE_GO}. Libérer de la place (ou FORCER=1 ./install.sh)"
fi
ok "Linux $(uname -m), ${LIBRE_GO} Go libres"

info "2/6 arduino-cli"
mkdir -p "$OUTILS/bin"
if [ ! -x "$CLI" ]; then
  curl -fL --progress-bar "https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_${ARCHIVE}.tar.gz" \
    | tar -xz -C "$OUTILS/bin" arduino-cli
fi
cat > "$CONF" <<CONF
board_manager:
  additional_urls:
    - https://espressif.github.io/arduino-esp32/package_esp32_index.json
directories:
  data: $OUTILS/arduino/data
  downloads: $OUTILS/arduino/staging
  user: $OUTILS/arduino/user
CONF
ok "$(cli version)"

info "3/6 Support ESP32 $VERSION_CORE (environ 1,2 Go à télécharger, plusieurs minutes)"
cli core update-index
if cli core list | grep -q "^esp32:esp32 *$VERSION_CORE "; then
  ok "déjà installé"
else
  cli core install "esp32:esp32@$VERSION_CORE"
  rm -rf "$OUTILS/arduino/staging"      # archives téléchargées, inutiles après installation
  ok "installé"
fi

info "4/6 Bibliothèques des capteurs"
cli lib install "${BIBLIOTHEQUES[@]}"
ok "${BIBLIOTHEQUES[*]}"

info "5/6 Accès au port série (groupe dialout)"
if id -nG "$USER" | grep -qw dialout; then
  ok "déjà autorisé"
else
  echo "    Votre mot de passe va être demandé (sudo)."
  sudo usermod -aG dialout "$USER"
  ok "autorisé. Les scripts du dossier HELPER marchent tout de suite ; pour les autres outils, fermer puis rouvrir la session."
fi
if dpkg -s brltty >/dev/null 2>&1; then
  alerte "brltty est installé : il peut « voler » les cartes à puce CH340."
  alerte "Si l'ESP32 n'apparaît pas dans ./diagnostic.sh :  sudo apt remove brltty  puis rebrancher la carte."
fi

info "6/6 Compilation d'essai"
cli compile --fqbn "$FQBN" "$ICI/croquis/test_clignotement" >/dev/null
ok "le programme de clignotement compile"

echo
ok "Installation terminée. Brancher l'ESP32, puis :"
echo "      ./televerser.sh test_clignotement     # la LED bleue doit clignoter"
echo "      ./televerser.sh test_moteurs && ./moniteur.sh"
