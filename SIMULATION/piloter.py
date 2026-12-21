#!/usr/bin/env python3
"""Piloter le robot depuis le PC (robot réel ou robot virtuel de EMULATION/).

Exemples :
  python piloter.py avancer --vitesse 40 --duree 1500
  python piloter.py gauche --vitesse 30
  python piloter.py stop
  python piloter.py clavier            # z/q/s/d ou flèches, espace = stop, +/- vitesse, x = quitter
  python piloter.py etat               # affiche les mesures en direct

Toutes les commandes passent par shared/limites.json : vitesse ≤ 100 %, durée ≤ 5 s,
PWM plafonné selon la batterie. Le robot s'arrête seul à la fin de chaque durée.
"""
import argparse
import sys
import time

from commun import Pilote, afficher_mesure, limites, options_communes

ACTIONS = ("avancer", "reculer", "gauche", "droite", "stop")


def mode_clavier(p: Pilote, vitesse: int) -> None:
    import termios
    import tty
    touches = {"z": "avancer", "s": "reculer", "q": "gauche", "d": "droite",
               "\x1b[A": "avancer", "\x1b[B": "reculer", "\x1b[D": "gauche", "\x1b[C": "droite", " ": "stop"}
    duree = 400  # courte : il faut garder la touche appuyée (répétition) pour continuer
    print("z/q/s/d ou flèches : bouger | espace : stop | + / - : vitesse | x : quitter")
    ancien = termios.tcgetattr(sys.stdin)
    try:
        tty.setcbreak(sys.stdin.fileno())
        while True:
            k = sys.stdin.read(1)
            if k == "\x1b":
                k += sys.stdin.read(2)
            if k in ("x", "X", "\x03"):
                break
            if k in "+-" and k:
                vitesse = max(0, min(limites.charger()["commandes"]["vitesse_max_pct"], vitesse + (10 if k == "+" else -10)))
            elif k in touches:
                r = p.envoyer(touches[k], vitesse, duree, attendre_ack=False)
                if r["statut"] == "refusee":
                    print("\n  refusée :", r["raison"])
            print(f"\rvitesse {vitesse:3d} % | {afficher_mesure(p.derniere_mesure)}        ", end="", flush=True)
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, ancien)
        print()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=ACTIONS + ("clavier", "etat"))
    ap.add_argument("--vitesse", type=float, default=40, help="0 à 100 %% (défaut 40)")
    ap.add_argument("--duree", type=float, help="ms (défaut et maximum : shared/limites.json)")
    options_communes(ap)
    a = ap.parse_args()

    p = Pilote(a.hote, a.port, a.id, a.api)
    try:
        m = p.attendre_mesure(6)
        print("Robot :", afficher_mesure(m))
        if a.action == "etat":
            while True:
                time.sleep(1)
                print(afficher_mesure(p.derniere_mesure))
        elif a.action == "clavier":
            mode_clavier(p, int(a.vitesse))
        else:
            try:
                r = p.envoyer(a.action, a.vitesse, a.duree)
            except limites.CommandeRefusee as e:
                sys.exit(f"Commande refusée : {e}")
            print(f"{a.action} -> {r['statut']} {r.get('raison') or ''} PWM={r.get('pwm', '')}")
            if r["statut"] in ("executee", "ajustee") and a.action != "stop":
                fin = time.monotonic() + (r.get("duree_ms") or (a.duree or limites.charger()["commandes"]["duree_defaut_ms"])) / 1000 + 0.5
                while time.monotonic() < fin:
                    time.sleep(0.5)
                    print(" ", afficher_mesure(p.derniere_mesure))
    except KeyboardInterrupt:
        pass
    finally:
        p.fermer()  # envoie toujours un stop en sortant


if __name__ == "__main__":
    main()
