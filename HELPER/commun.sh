# Réglages et fonctions partagés par les scripts du dossier HELPER (ne pas lancer seul)
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTILS="$ICI/.outils"
CLI="$OUTILS/bin/arduino-cli"
CONF="$OUTILS/arduino-cli.yaml"
FQBN="esp32:esp32:esp32"          # carte « ESP32 Dev Module »
VERSION_CORE="3.3.13"
BIBLIOTHEQUES=("OneWire" "DallasTemperature" "Adafruit MPU6050" "ArduinoJson")

info()   { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
ok()     { printf '\033[1;32m OK\033[0m %s\n' "$*"; }
alerte() { printf '\033[1;33m /!\\\033[0m %s\n' "$*"; }
erreur() { printf '\033[1;31mERREUR\033[0m %s\n' "$*" >&2; exit 1; }

cli() { "$CLI" --config-file "$CONF" "$@"; }

verifier_installation() {
  [ -x "$CLI" ] && [ -f "$CONF" ] || erreur "outils absents : lancer d'abord ./install.sh"
}

# Port série de l'ESP32 : 1er argument, sinon détection par la puce USB
# (CP210x, CH340, FTDI, USB natif Espressif), sinon le premier /dev/ttyUSB*.
trouver_port() {
  if [ -n "${1:-}" ]; then echo "$1"; return; fi
  local p vid
  for p in /dev/ttyUSB* /dev/ttyACM*; do
    [ -e "$p" ] || continue
    vid="$(udevadm info -q property "$p" 2>/dev/null | sed -n 's/^ID_VENDOR_ID=//p')"
    case "$vid" in 10c4|1a86|0403|303a) echo "$p"; return;; esac
  done
  for p in /dev/ttyUSB*; do [ -e "$p" ] && { echo "$p"; return; }; done
  erreur "aucun ESP32 détecté. Vérifier le câble (certains ne font que la charge), puis lancer ./diagnostic.sh"
}

# Lance une commande avec le droit d'accès au port série (groupe dialout),
# même si la session n'a pas encore été rouverte après install.sh.
avec_dialout() {
  if id -nG | grep -qw dialout; then
    "$@"
  elif id -nG "$USER" | grep -qw dialout; then
    sg dialout -c "$(printf '%q ' "$@")"
  else
    erreur "pas d'accès au port série : lancer ./install.sh (ou sudo usermod -aG dialout $USER)"
  fi
}
