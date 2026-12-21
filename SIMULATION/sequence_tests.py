#!/usr/bin/env python3
"""Séquence des 6 tests moteurs (les mêmes que HELPER/croquis/test_moteurs), envoyée à distance.

  1 avancer  2 reculer  3 tourner à gauche  4 tourner à droite  5 montée en vitesse  6 arrêt d'urgence

Chaque test attend l'acquittement du robot et vérifie le PWM renvoyé. Un stop est envoyé entre chaque test
et à la fin, même en cas d'erreur ou de Ctrl+C.
Usage : python sequence_tests.py [--vitesse 40] [--duree 1500] [--api http://localhost:8017]
"""
import argparse
import sys
import time

from commun import Pilote, afficher_mesure, limites, options_communes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vitesse", type=float, default=40)
    ap.add_argument("--duree", type=float, default=1500)
    options_communes(ap)
    a = ap.parse_args()

    p = Pilote(a.hote, a.port, a.id, a.api)
    resultats = []

    def test(nom, action, vitesse, duree, attendu=("executee", "ajustee")):
        r = p.envoyer(action, vitesse, duree)
        pwm = r.get("pwm")
        bat = (p.derniere_mesure or {}).get("mesures", {}).get("batterie_v")
        plafond = limites.pwm_autorise(bat)
        ok = r["statut"] in attendu and (pwm is None or all(abs(x) <= plafond for x in pwm))
        resultats.append((nom, ok))
        print(f"{'OK   ' if ok else 'ECHEC'} {nom:<22} {r['statut']:<10} PWM={pwm} (plafond {plafond}) {r.get('raison') or ''}")
        time.sleep(duree / 1000 + 0.3)
        p.envoyer("stop", 0, attendre_ack=False)
        time.sleep(limites.charger()["moteurs"]["pause_inversion_ms"] / 1000 + 0.2)

    try:
        m = p.attendre_mesure(6)
        print("Robot :", afficher_mesure(m))
        if m is None:
            sys.exit("Aucune mesure reçue : le robot (ou robot_virtuel.py) est-il lancé ?")
        if not m.get("moteurs_actifs", True):
            sys.exit(f"Robot en {m['etat']} ({', '.join(m['pannes'])}) : corriger la panne avant de tester les moteurs.")
        test("1 avancer", "avancer", a.vitesse, a.duree)
        test("2 reculer", "reculer", a.vitesse, a.duree)
        test("3 gauche", "gauche", a.vitesse, a.duree)
        test("4 droite", "droite", a.vitesse, a.duree)
        for v in (20, 40, 60, 80, 100):
            test(f"5 vitesse {v} %", "avancer", v, 600)
        # 6 : arrêt d'urgence en pleine course
        p.envoyer("avancer", a.vitesse, 3000)
        time.sleep(0.8)
        r = p.envoyer("stop", 0)
        ok = r["statut"] == "executee" and r.get("pwm") == [0, 0]
        resultats.append(("6 arrêt d'urgence", ok))
        print(f"{'OK   ' if ok else 'ECHEC'} 6 arrêt d'urgence      {r['statut']} PWM={r.get('pwm')}")
    except KeyboardInterrupt:
        print("\nInterrompu.")
    finally:
        p.fermer()
    n = sum(ok for _, ok in resultats)
    print(f"\n{n}/{len(resultats)} tests réussis")
    sys.exit(0 if resultats and n == len(resultats) else 1)


if __name__ == "__main__":
    main()
