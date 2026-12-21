"""Diagnostic des pannes : même logique que firmware/vehicule_iot/diagnostic.cpp.

Gravité : 3 = arrêt immédiat, 2 = alerte (arrêt sous limites.alimentation.arret_v), 1 = alerte.
Une panne commence strictement au-delà du seuil.
"""
from __future__ import annotations

import json
from functools import lru_cache

from . import DOSSIER_SHARED, limites

GRAVITE = {"CAPTEUR_HS": 3, "SURCHAUFFE": 3, "VIBRATION": 3, "BATTERIE_FAIBLE": 2, "PRESSION_BASSE": 1}
NOMS_CAPTEURS = {"temperature_c": "de température", "vibration_g": "de vibration",
                 "pression_pct": "de pression", "batterie_v": "de tension batterie"}


@lru_cache(maxsize=1)
def charger_seuils() -> dict:
    with open(DOSSIER_SHARED / "seuils.json", encoding="utf-8") as f:
        return json.load(f)


def diagnostiquer(mesures: dict, seuils: dict | None = None, lim: dict | None = None) -> dict:
    """Renvoie {"etat", "pannes", "message", "messages", "moteurs_actifs"}."""
    s = seuils or charger_seuils()
    a = (lim or limites.charger())["alimentation"]
    pannes: list[tuple[str, str]] = []
    arret = False

    hs = [cle for cle in NOMS_CAPTEURS if mesures.get(cle) is None]
    t = mesures.get("temperature_c")
    if t is not None and t <= s["temperature"]["invalide_c"]:
        hs.append("temperature_c")
    for cle in hs:
        pannes.append(("CAPTEUR_HS", s["capteur_hs"]["message"].format(capteur=NOMS_CAPTEURS[cle])))
    if hs:
        arret = True

    if t is not None and t > s["temperature"]["max_c"]:
        pannes.append(("SURCHAUFFE", s["temperature"]["message"]))
    vib = mesures.get("vibration_g")
    if vib is not None and vib > s["vibration"]["max_g"]:
        pannes.append(("VIBRATION", s["vibration"]["message"]))
    bat = mesures.get("batterie_v")
    if bat is not None and bat < a["alerte_v"]:
        pannes.append(("BATTERIE_FAIBLE", s["batterie"]["message"]))
        if bat < a["arret_v"]:
            arret = True
    p = mesures.get("pression_pct")
    if p is not None and p < s["pression"]["min_pct"]:
        pannes.append(("PRESSION_BASSE", s["pression"]["message"]))

    pannes.sort(key=lambda x: -GRAVITE[x[0]])
    codes = list(dict.fromkeys(code for code, _ in pannes))
    if any(GRAVITE[c] == 3 for c in codes):
        arret = True
    gravite_max = max((GRAVITE[c] for c in codes), default=0)
    etat = "OK" if not codes else ("PANNE" if gravite_max == 3 or arret else "ALERTE")
    messages = list(dict.fromkeys(msg for _, msg in pannes))
    return {"etat": etat, "pannes": codes, "message": messages[0] if messages else "",
            "messages": messages, "moteurs_actifs": not arret}
