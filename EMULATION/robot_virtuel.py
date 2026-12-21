#!/usr/bin/env python3
"""Robot virtuel : se comporte comme l'ESP32 sur le réseau, sans matériel ni piles.

- publie ses mesures sur vehicule/<id>/mesures (même format que le firmware) ;
- annonce en_ligne / hors_ligne (testament MQTT) ;
- exécute les commandes de vehicule/<id>/commande en appliquant shared/limites.json,
  exactement comme le firmware : bornes, rampe, pause d'inversion, arrêt à la fin de la durée ;
- se met en sécurité seul en cas de panne (diagnostic local, comme l'ESP32) ;
- accepte des pannes injectées sur vehicule/<id>/emulation ou au clavier.

Physique simplifiée (ordres de grandeur) : piles salines dont la tension chute sous le courant,
moteurs qui chauffent avec la vitesse, vibrations qui augmentent avec la vitesse.

Usage : python robot_virtuel.py [--hote localhost] [--id robot-17] [--periode 1]
Clavier : t surchauffe | v vibrations | p pression | b batterie | c capteur débranché | n normal | q quitter
"""
from __future__ import annotations

import argparse
import os
import json
import math
import random
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
import paho.mqtt.client as mqtt  # noqa: E402

from vehicule_commun import diagnostic, limites, protocole  # noqa: E402

LIM = limites.charger()
M = LIM["moteurs"]

# Piles salines : f.é.m. qui baisse avec la charge consommée, résistance interne élevée
FEM_NEUVE_V = 9.6
FEM_VIDE_V = 6.0
CAPACITE_MAH = 600            # capacité utile d'AA salines à ~0,5 A (ordre de grandeur)
R_INTERNE_OHM = 2.4           # 6 piles × ~0,4 ohm
I_REPOS_A = 0.12              # ESP32 + L298N + capteurs
I_MOTEUR_MAX_A = 0.25         # par moteur à pleine tension
I_DEMARRAGE_A = 0.8           # pointe par moteur quand il démarre


class Robot:
    def __init__(self, device_id: str):
        self.id = device_id
        self.verrou = threading.Lock()
        self.pwm = [0.0, 0.0]          # appliqué, avec rampe (-255..255)
        self.cible = [0, 0]            # demandé
        self.fin_commande = 0.0
        self.pause_jusqua = 0.0
        self.consomme_mah = 0.0
        self.temp_moteur = 30.0
        self.pression = 70.0
        self.pannes_injectees: dict[str, float | None] = {}
        self.securite = False          # arrêt forcé par le diagnostic local
        self.batterie_v = FEM_NEUVE_V
        self.seq = 0
        self.debut = time.monotonic()

    # --- commandes (mêmes règles que le firmware)
    def appliquer_commande(self, brute: dict) -> dict:
        try:
            c = limites.valider_commande(brute)
        except limites.CommandeRefusee as e:
            return {"id": str(brute.get("id", "")), "statut": "refusee", "raison": str(e)}
        with self.verrou:
            if c.action != "stop" and self.securite:
                return {"id": c.id, "statut": "refusee", "raison": "robot en panne : seul stop est accepté"}
            pwm = limites.vitesse_vers_pwm(c.vitesse_pct, self.batterie_v)
            g, d = limites.SENS[c.action]
            nouvelle = [g * pwm, d * pwm]
            # inversion de sens : arrêt puis pause, pour éviter la pointe de courant
            if any(a * b < 0 for a, b in zip(self.pwm, nouvelle)):
                self.pwm = [0.0, 0.0]
                self.pause_jusqua = time.monotonic() + M["pause_inversion_ms"] / 1000
            self.cible = nouvelle
            self.fin_commande = time.monotonic() + c.duree_ms / 1000
        statut = "ajustee" if c.ajustements else "executee"
        return {"id": c.id, "statut": statut, "raison": "; ".join(c.ajustements), "pwm": nouvelle}

    def arreter(self):
        with self.verrou:
            self.cible = [0, 0]
            self.pwm = [0.0, 0.0]

    # --- simulation physique, appelée toutes les dt secondes
    def pas(self, dt: float) -> None:
        with self.verrou:
            t = time.monotonic()
            if t >= self.fin_commande:
                self.cible = [0, 0]
            if t < self.pause_jusqua:
                cible = [0, 0]
            else:
                cible = self.cible
            demarrages = 0
            for i in range(2):
                ecart = cible[i] - self.pwm[i]
                pas_max = M["rampe_pwm_par_s"] * dt
                if self.pwm[i] == 0 and cible[i] != 0:
                    demarrages += 1
                self.pwm[i] += max(-pas_max, min(pas_max, ecart))
            # courant et tension des piles
            charge = sum(abs(p) / 255 for p in self.pwm)
            courant = I_REPOS_A + I_MOTEUR_MAX_A * charge + I_DEMARRAGE_A * demarrages
            self.consomme_mah += courant * 1000 * dt / 3600
            fem = FEM_NEUVE_V - (FEM_NEUVE_V - FEM_VIDE_V) * min(1, self.consomme_mah / CAPACITE_MAH)
            self.batterie_v = fem - R_INTERNE_OHM * courant
            # échauffement : monte avec la vitesse, redescend vers 30 °C au repos
            self.temp_moteur += (30 + 35 * charge / 2 - self.temp_moteur) * dt / 40

    def mesures(self) -> dict:
        with self.verrou:
            vitesse = sum(abs(p) for p in self.pwm) / 510
            m = {
                "temperature_c": round(self.temp_moteur + random.uniform(-0.3, 0.3), 1),
                "vibration_g": round(abs(random.gauss(0.05 + 0.5 * vitesse, 0.05)), 2),
                "pression_pct": round(self.pression + random.uniform(-1, 1), 1),
                "batterie_v": round(self.batterie_v + random.uniform(-0.03, 0.03), 2),
            }
            for panne in self.pannes_injectees:
                if panne == "surchauffe":
                    m["temperature_c"] = 74.5
                elif panne == "vibrations":
                    m["vibration_g"] = 2.3
                elif panne == "pression":
                    m["pression_pct"] = 12.0
                elif panne == "batterie":
                    m["batterie_v"] = 6.8
                elif panne == "batterie_vide":
                    m["batterie_v"] = 6.2
                elif panne == "capteur":
                    m["temperature_c"] = -127.0
        return m

    def message(self) -> dict:
        m = self.mesures()
        d = diagnostic.diagnostiquer(m)
        # décision de sécurité LOCALE, comme sur l'ESP32
        if not d["moteurs_actifs"]:
            if not self.securite:
                print(f"\n>>> {d['etat']} {d['pannes']} : moteurs arrêtés par le robot")
            self.securite = True
            self.arreter()
        elif self.securite:
            self.securite = False
            print("\n>>> retour à la normale")
        self.seq += 1
        return {"device_id": self.id, "seq": self.seq, "uptime_ms": int((time.monotonic() - self.debut) * 1000),
                "mesures": m, "etat": d["etat"], "pannes": d["pannes"], "message": d["message"],
                "moteurs_actifs": d["moteurs_actifs"], "pwm": [round(p) for p in self.pwm], "source": "emulation"}

    def injecter(self, nom: str) -> None:
        with self.verrou:
            if nom == "normal":
                self.pannes_injectees.clear()
            elif nom == "piles_neuves":
                self.consomme_mah = 0
            elif nom in ("surchauffe", "vibrations", "pression", "batterie", "batterie_vide", "capteur"):
                self.pannes_injectees[nom] = None
        print(f"\n>>> injection : {nom}")


TOUCHES = {"t": "surchauffe", "v": "vibrations", "p": "pression", "b": "batterie", "x": "batterie_vide",
           "c": "capteur", "n": "normal", "r": "piles_neuves"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hote", default="localhost")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--id", default=protocole.DEVICE_ID_DEFAUT)
    ap.add_argument("--periode", type=float, default=1.0, help="secondes entre deux mesures (ESP32 : 5)")
    ap.add_argument("--sans-clavier", action="store_true")
    ap.add_argument("--tls", action="store_true",
                    help="courtier de production (port 8883) ; identifiant = --id, mot de passe dans $MQTT_MOT_DE_PASSE_ROBOT")
    args = ap.parse_args()

    robot = Robot(args.id)
    s = lambda canal: protocole.sujet(args.id, canal)  # noqa: E731
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"emulation-{args.id}")
    client.will_set(s(protocole.CONNEXION), "hors_ligne", qos=1, retain=True)
    if args.tls:
        client.tls_set()  # autorités de certification du système (Let's Encrypt)
        client.username_pw_set(args.id, os.environ.get("MQTT_MOT_DE_PASSE_ROBOT", ""))
    connecte = threading.Event()

    def on_connect(c, _u, _f, code, _p):
        if code.is_failure:
            print("Connexion MQTT refusée :", code)
            return
        c.subscribe([(s(protocole.COMMANDE), 1), (s(protocole.EMULATION), 1)])
        c.publish(s(protocole.CONNEXION), "en_ligne", qos=1, retain=True)
        connecte.set()
        print(f"Robot virtuel {args.id} connecté à {args.hote}:{args.port}")

    def on_disconnect(*_a):
        connecte.clear()
        robot.arreter()  # arret_si_hors_ligne
        print("\n>>> connexion perdue : moteurs arrêtés")

    def on_message(c, _u, msg):
        try:
            brut = json.loads(msg.payload)
        except ValueError:
            return
        if msg.topic == s(protocole.EMULATION):
            robot.injecter(str(brut.get("panne", "")))
            return
        ack = robot.appliquer_commande(brut)
        print(f"\n<<< commande {brut.get('action')} -> {ack['statut']} {ack.get('raison', '')}")
        c.publish(s(protocole.ACQUITTEMENT), json.dumps(ack), qos=1)

    client.on_connect, client.on_disconnect, client.on_message = on_connect, on_disconnect, on_message
    client.reconnect_delay_set(1, 30)
    client.connect_async(args.hote, args.port, keepalive=60)
    client.loop_start()

    if not args.sans_clavier:
        def clavier():
            for ligne in sys.stdin:
                k = ligne.strip().lower()[:1]
                if k == "q":
                    break
                if k in TOUCHES:
                    robot.injecter(TOUCHES[k])
            arret.set()
        threading.Thread(target=clavier, daemon=True).start()
        print(__doc__.strip().splitlines()[-1])

    arret = threading.Event()
    dt, prochain = 0.05, 0.0
    try:
        while not arret.is_set():
            robot.pas(dt)
            if time.monotonic() >= prochain:
                prochain = time.monotonic() + args.periode
                msg = robot.message()
                if connecte.is_set():
                    client.publish(s(protocole.MESURES), json.dumps(msg, separators=(",", ":")), qos=0)
                v = msg["mesures"]
                print(f"\rT={v['temperature_c']}C V={v['vibration_g']}g P={v['pression_pct']}% "
                      f"B={v['batterie_v']}V PWM={msg['pwm']} | {msg['etat']} {' '.join(msg['pannes'])}      ",
                      end="", flush=True)
            time.sleep(dt)
    except KeyboardInterrupt:
        pass
    finally:
        client.publish(s(protocole.CONNEXION), "hors_ligne", qos=1, retain=True).wait_for_publish(2)
        client.loop_stop()
        client.disconnect()
        print("\nRobot virtuel arrêté.")


if __name__ == "__main__":
    main()
