#!/usr/bin/env bash
# Vérifie que tout est prêt : outils, carte détectée, droit d'accès au port série.
# Usage : ./diagnostic.sh   (à copier dans le groupe en cas de problème)
source "$(dirname "${BASH_SOURCE[0]}")/commun.sh"

info "Outils"
if [ -x "$CLI" ] && [ -f "$CONF" ]; then
  ok "$(cli version)"
  cli core list | grep esp32 || alerte "support ESP32 absent : relancer ./install.sh"
else
  alerte "outils absents : lancer ./install.sh"
fi

info "Puce USB de l'ESP32"
lsusb | grep -iE "10c4:|1a86:|0403:|303a:" || alerte "aucune puce connue (CP210x, CH340, FTDI, Espressif). Changer de câble ou de port USB."

info "Ports série"
PORTS=$(ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null)
if [ -n "$PORTS" ]; then ls -l $PORTS; else alerte "aucun port série"; fi
P="$(trouver_port 2>/dev/null)" && ok "port retenu : $P"

info "Droit d'accès"
if id -nG "$USER" | grep -qw dialout; then ok "$USER est dans le groupe dialout"; else alerte "pas dans le groupe dialout : lancer ./install.sh"; fi

if dpkg -s brltty >/dev/null 2>&1 && lsusb | grep -q "1a86:" && ! ls /dev/ttyUSB* >/dev/null 2>&1; then
  alerte "puce CH340 vue mais aucun port : brltty la bloque. Faire : sudo apt remove brltty, puis rebrancher."
fi

info "Messages récents du noyau (nécessite parfois sudo)"
dmesg 2>/dev/null | grep -iE "ttyUSB|cp210|ch341|brltty" | tail -5 || true
