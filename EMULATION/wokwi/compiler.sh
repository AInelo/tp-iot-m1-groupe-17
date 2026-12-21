#!/usr/bin/env bash
# Compile le croquis Arduino pour Wokwi (sortie : EMULATION/wokwi/build/firmware.{bin,elf}).
# Usage : ./compiler.sh [dossier_ou_fichier_ino]   (par défaut : arduino/code_base_ESP32_BenNevis_J1.ino)
set -euo pipefail
DOSSIER_WOKWI="$(cd "$(dirname "$0")" && pwd)"
RACINE="$(cd "$DOSSIER_WOKWI/../.." && pwd)"
[ -x "$RACINE/HELPER/.outils/bin/arduino-cli" ] || { echo "Lancer d'abord HELPER/install.sh"; exit 1; }
source "$RACINE/HELPER/commun.sh"
SOURCE="${1:-$RACINE/arduino/code_base_ESP32_BenNevis_J1.ino}"

# arduino-cli exige un dossier qui porte le nom du .ino : on copie dans un dossier temporaire
TRAVAIL="$(mktemp -d)"; trap 'rm -rf "$TRAVAIL"' EXIT
if [ -d "$SOURCE" ]; then NOM="$(basename "$SOURCE")"; cp -r "$SOURCE" "$TRAVAIL/$NOM"
else NOM="$(basename "$SOURCE" .ino)"; mkdir "$TRAVAIL/$NOM"; cp "$SOURCE" "$TRAVAIL/$NOM/"; fi

mkdir -p "$DOSSIER_WOKWI/build"
"$CLI" --config-file "$CONF" compile --fqbn "$FQBN" --output-dir "$TRAVAIL/sortie" "$TRAVAIL/$NOM"
cp "$TRAVAIL/sortie/$NOM.ino.merged.bin" "$DOSSIER_WOKWI/build/firmware.bin" 2>/dev/null || cp "$TRAVAIL/sortie/$NOM.ino.bin" "$DOSSIER_WOKWI/build/firmware.bin"
cp "$TRAVAIL/sortie/$NOM.ino.elf" "$DOSSIER_WOKWI/build/firmware.elf"
echo "Prêt : $DOSSIER_WOKWI/build/firmware.bin — ouvrir diagram.json avec l'extension Wokwi de VS Code, ou : wokwi-cli $DOSSIER_WOKWI"
