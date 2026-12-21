"""Limites matérielles (shared/limites.json) et contrôle des commandes.

Règle : une commande qui sort des bornes est RAMENÉE dans les bornes (et signalée),
jamais exécutée telle quelle. Une action inconnue est refusée.
Le firmware applique les mêmes règles (limites.h généré) : c'est la dernière barrière.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache

from . import DOSSIER_SHARED


class CommandeRefusee(ValueError):
    """Commande impossible à rendre sûre (action inconnue, format invalide)."""


@lru_cache(maxsize=1)
def charger(chemin: str | None = None) -> dict:
    with open(chemin or DOSSIER_SHARED / "limites.json", encoding="utf-8") as f:
        return json.load(f)


def pwm_autorise(batterie_v: float | None, lim: dict | None = None) -> int:
    """PWM maximal pour que les moteurs ne reçoivent pas plus de moteurs.tension_max_v.

    Tension moteur ≈ (tension piles − chute du L298N) × pwm / 255.
    Sans mesure de batterie fiable, on suppose les piles au maximum (cas le plus prudent).
    """
    lim = lim or charger()
    m, a = lim["moteurs"], lim["alimentation"]
    v = batterie_v if batterie_v and 0 < batterie_v <= a["tension_max_v"] * 1.2 else a["tension_max_v"]
    disponible = v - m["chute_l298n_v"]
    if disponible <= 0:
        return 0
    return min(m["pwm_max"], math.floor(m["pwm_max"] * m["tension_max_v"] / disponible))


def vitesse_vers_pwm(vitesse_pct: float, batterie_v: float | None, lim: dict | None = None) -> int:
    """0 % -> 0 ; 1..100 % -> de pwm_min_demarrage à pwm_autorise (les moteurs ne tournent pas en dessous)."""
    lim = lim or charger()
    if vitesse_pct <= 0:
        return 0
    haut = pwm_autorise(batterie_v, lim)
    bas = min(lim["moteurs"]["pwm_min_demarrage"], haut)
    return math.floor(bas + (haut - bas) * min(vitesse_pct, 100) / 100 + 0.5)  # même arrondi que limites.h


SENS = {  # (gauche, droit) : +1 avant, -1 arrière, 0 arrêt
    "avancer": (1, 1),
    "reculer": (-1, -1),
    "gauche": (-1, 1),
    "droite": (1, -1),
    "stop": (0, 0),
}


@dataclass
class Commande:
    action: str
    vitesse_pct: int
    duree_ms: int
    id: str = ""
    ajustements: list[str] = field(default_factory=list)

    def message(self) -> dict:
        return {"id": self.id, "action": self.action, "vitesse_pct": self.vitesse_pct, "duree_ms": self.duree_ms}


def valider_commande(brute: dict, lim: dict | None = None) -> Commande:
    """Vérifie et borne une commande. Lève CommandeRefusee si elle n'a pas de sens."""
    lim = lim or charger()
    c = lim["commandes"]
    if not isinstance(brute, dict):
        raise CommandeRefusee("la commande doit être un objet JSON")
    action = brute.get("action")
    if action not in c["actions"]:
        raise CommandeRefusee(f"action inconnue : {action!r} (attendu : {', '.join(c['actions'])})")

    ajust: list[str] = []

    def nombre(cle: str, defaut: float) -> float:
        v = brute.get(cle, defaut)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise CommandeRefusee(f"{cle} doit être un nombre")
        return v

    vitesse = nombre("vitesse_pct", 0 if action == "stop" else 50)
    duree = nombre("duree_ms", c["duree_defaut_ms"])
    if action == "stop":
        vitesse, duree = 0, 0
    else:
        if not 0 <= vitesse <= c["vitesse_max_pct"]:
            ajust.append(f"vitesse ramenée de {vitesse} à {min(max(vitesse, 0), c['vitesse_max_pct'])} %")
            vitesse = min(max(vitesse, 0), c["vitesse_max_pct"])
        if not 0 < duree <= c["duree_max_ms"]:
            nouvelle = min(max(duree, c["intervalle_min_ms"]), c["duree_max_ms"])
            ajust.append(f"durée ramenée de {duree} à {nouvelle} ms")
            duree = nouvelle
    return Commande(action=action, vitesse_pct=round(vitesse), duree_ms=round(duree),
                    id=str(brute.get("id", ""))[:40], ajustements=ajust)


def verifier_coherence(lim: dict | None = None) -> list[str]:
    """Contrôle que le fichier lui-même ne promet rien de dangereux. Renvoie la liste des erreurs."""
    lim = lim or charger()
    err = []
    a, p, e, m = lim["alimentation"], lim["pont_diviseur_batterie"], lim["esp32"], lim["moteurs"]
    v_adc = a["tension_max_v"] * p["r_bas_ohm"] / (p["r_haut_ohm"] + p["r_bas_ohm"])
    if v_adc >= e["tension_entree_max_v"]:
        err.append(f"pont diviseur : {v_adc:.2f} V sur l'ESP32 (max {e['tension_entree_max_v']} V)")
    if not a["arret_v"] < a["alerte_v"] < a["tension_nominale_v"] <= a["tension_max_v"]:
        err.append("alimentation : il faut arret_v < alerte_v < tension_nominale_v <= tension_max_v")
    if a["tension_max_v"] > lim["l298n"]["tension_puissance_max_v"]:
        err.append("piles au-delà de ce que supporte le L298N")
    if not 0 < m["pwm_min_demarrage"] < m["pwm_max"] <= 255:
        err.append("moteurs : il faut 0 < pwm_min_demarrage < pwm_max <= 255")
    if (e["tension_entree_max_v"] - 2.0) / lim["led"]["resistance_min_ohm"] * 1000 > e["courant_gpio_max_ma"]:
        err.append("LED : résistance trop faible pour une sortie de l'ESP32")
    return err
