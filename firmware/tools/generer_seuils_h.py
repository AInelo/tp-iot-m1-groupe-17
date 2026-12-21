#!/usr/bin/env python3
"""Génère firmware/vehicule_iot/seuils.h et limites.h depuis shared/seuils.json et shared/limites.json.

À relancer après chaque modification d'un des deux JSON :  python3 firmware/tools/generer_seuils_h.py
Refuse de générer si limites.json est incohérent (pont diviseur, ordre des tensions, etc.).
"""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "shared"))
from vehicule_commun import limites as L  # noqa: E402

SORTIE = RACINE / "firmware" / "vehicule_iot"
ENTETE = "// GÉNÉRÉ par firmware/tools/generer_seuils_h.py depuis shared/{src} : NE PAS ÉDITER À LA MAIN.\n#pragma once\n\n"


def c_chaine(t: str) -> str:
    return '"' + t.replace("\\", "\\\\").replace('"', '\\"') + '"'


def flottant(v) -> str:
    return f"{float(v)}f"


def seuils_h(s: dict, lim: dict) -> str:
    a = lim["alimentation"]
    lignes = [
        f"#define PERIODE_ENVOI_MS        {s['periode_envoi_ms']}",
        f"#define SEUIL_TEMPERATURE_MAX_C {flottant(s['temperature']['max_c'])}",
        f"#define TEMPERATURE_INVALIDE_C  {flottant(s['temperature']['invalide_c'])}",
        f"#define SEUIL_VIBRATION_MAX_G   {flottant(s['vibration']['max_g'])}",
        f"#define SEUIL_PRESSION_MIN_PCT  {flottant(s['pression']['min_pct'])}",
        f"#define SEUIL_BATTERIE_ALERTE_V {flottant(a['alerte_v'])}",
        f"#define SEUIL_BATTERIE_ARRET_V  {flottant(a['arret_v'])}",
        "",
        f"#define MSG_SURCHAUFFE     {c_chaine(s['temperature']['message'])}",
        f"#define MSG_VIBRATION      {c_chaine(s['vibration']['message'])}",
        f"#define MSG_PRESSION_BASSE {c_chaine(s['pression']['message'])}",
        f"#define MSG_BATTERIE       {c_chaine(s['batterie']['message'])}",
        f"#define MSG_CAPTEUR_HS     {c_chaine(s['capteur_hs']['message'].replace('{capteur}', '%s'))}  // printf : nom du capteur",
    ]
    return ENTETE.format(src="seuils.json") + "\n".join(lignes) + "\n"


def limites_h(lim: dict) -> str:
    a, p, m, c = lim["alimentation"], lim["pont_diviseur_batterie"], lim["moteurs"], lim["commandes"]
    facteur = (p["r_haut_ohm"] + p["r_bas_ohm"]) / p["r_bas_ohm"]
    lignes = [
        "// Alimentation (6 piles AA)",
        f"#define BAT_TENSION_MAX_V      {flottant(a['tension_max_v'])}",
        f"#define BAT_MOYENNE_MS         {a['moyenne_mesure_ms']}",
        f"#define FACTEUR_PONT_DIVISEUR  {flottant(round(facteur, 4))}  // V_batterie = V_adc x facteur",
        "",
        "// Moteurs : PWM_AUTORISE(v) plafonne la tension moteur à MOTEUR_TENSION_MAX_V",
        f"#define MOTEUR_TENSION_MAX_V   {flottant(m['tension_max_v'])}",
        f"#define CHUTE_L298N_V          {flottant(m['chute_l298n_v'])}",
        f"#define PWM_MAX                {m['pwm_max']}",
        f"#define PWM_MIN_DEMARRAGE      {m['pwm_min_demarrage']}",
        f"#define RAMPE_PWM_PAR_S        {m['rampe_pwm_par_s']}",
        f"#define PAUSE_INVERSION_MS     {m['pause_inversion_ms']}",
        "",
        "// Commandes reçues par le réseau",
        f"#define VITESSE_MAX_PCT        {c['vitesse_max_pct']}",
        f"#define DUREE_MAX_MS           {c['duree_max_ms']}",
        f"#define DUREE_DEFAUT_MS        {c['duree_defaut_ms']}",
        f"#define INTERVALLE_MIN_MS      {c['intervalle_min_ms']}",
        f"#define ARRET_SI_HORS_LIGNE    {str(c['arret_si_hors_ligne']).lower()}",
        "",
        "// Même formule que shared/vehicule_commun/limites.py",
        "static inline int pwmAutorise(float vBatterie) {",
        "  float v = (vBatterie > 0 && vBatterie <= BAT_TENSION_MAX_V * 1.2f) ? vBatterie : BAT_TENSION_MAX_V;",
        "  float dispo = v - CHUTE_L298N_V;",
        "  if (dispo <= 0) return 0;",
        "  int p = (int)(PWM_MAX * MOTEUR_TENSION_MAX_V / dispo);",
        "  return p > PWM_MAX ? PWM_MAX : p;",
        "}",
        "",
        "static inline int vitesseVersPwm(float vitessePct, float vBatterie) {",
        "  if (vitessePct <= 0) return 0;",
        "  if (vitessePct > VITESSE_MAX_PCT) vitessePct = VITESSE_MAX_PCT;",
        "  int haut = pwmAutorise(vBatterie);",
        "  int bas = PWM_MIN_DEMARRAGE < haut ? PWM_MIN_DEMARRAGE : haut;",
        "  return (int)(bas + (haut - bas) * vitessePct / 100.0f + 0.5f);",
        "}",
    ]
    return ENTETE.format(src="limites.json") + "\n".join(lignes) + "\n"


def main():
    lim = L.charger()
    erreurs = L.verifier_coherence(lim)
    if erreurs:
        sys.exit("limites.json incohérent :\n- " + "\n- ".join(erreurs))
    s = json.loads((RACINE / "shared" / "seuils.json").read_text(encoding="utf-8"))
    (SORTIE / "seuils.h").write_text(seuils_h(s, lim), encoding="utf-8")
    (SORTIE / "limites.h").write_text(limites_h(lim), encoding="utf-8")
    print(f"Écrits : {SORTIE / 'seuils.h'} et {SORTIE / 'limites.h'}")


if __name__ == "__main__":
    main()
