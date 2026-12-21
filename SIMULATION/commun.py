"""Connexion partagée par les scripts de SIMULATION : envoi d'une commande et attente de l'acquittement.

Deux chemins possibles :
- MQTT direct (par défaut) : PC -> courtier -> robot (réel ou virtuel) ;
- --api URL : PC -> BACKEND (clé opérateur) -> courtier -> robot. Le BACKEND applique aussi les limites.
Dans les deux cas, la commande est d'abord vérifiée ICI avec shared/limites.json.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
from vehicule_commun import diagnostic, limites, protocole  # noqa: E402,F401


class Pilote:
    def __init__(self, hote="localhost", port=1883, device_id=protocole.DEVICE_ID_DEFAUT, api: str | None = None):
        self.device_id = device_id
        self.api = api.rstrip("/") if api else None
        self.derniere_mesure: dict | None = None
        self.en_ligne: bool | None = None
        self._acks: dict[str, dict] = {}
        self._cond = threading.Condition()
        self._dernier_envoi = 0.0
        import paho.mqtt.client as mqtt
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"simulation-{uuid.uuid4().hex[:6]}")
        self.client.on_message = self._message
        self.client.on_connect = lambda c, *_: c.subscribe([
            (self._s(protocole.ACQUITTEMENT), 1), (self._s(protocole.MESURES), 0), (self._s(protocole.CONNEXION), 1)])
        self.client.connect(hote, port, keepalive=30)
        self.client.loop_start()

    def _s(self, canal):
        return protocole.sujet(self.device_id, canal)

    def _message(self, _c, _u, msg):
        texte = msg.payload.decode(errors="replace")
        if msg.topic.endswith(protocole.CONNEXION):
            self.en_ligne = texte.strip('"') == "en_ligne"
            return
        try:
            brut = json.loads(texte)
        except ValueError:
            return
        with self._cond:
            if msg.topic.endswith(protocole.MESURES):
                self.derniere_mesure = brut
            elif isinstance(brut, dict) and brut.get("id"):
                self._acks[brut["id"]] = brut
            self._cond.notify_all()

    def attendre_mesure(self, delai=6.0) -> dict | None:
        fin = time.monotonic() + delai
        with self._cond:
            while self.derniere_mesure is None and time.monotonic() < fin:
                self._cond.wait(0.2)
        return self.derniere_mesure

    def envoyer(self, action: str, vitesse_pct: float = 50, duree_ms: float | None = None,
                attendre_ack=True, delai_ack=2.0) -> dict:
        brute = {"action": action, "vitesse_pct": vitesse_pct, "id": uuid.uuid4().hex[:12]}
        if duree_ms is not None:
            brute["duree_ms"] = duree_ms
        c = limites.valider_commande(brute)  # lève CommandeRefusee
        for a in c.ajustements:
            print(f"  ! limite : {a}")
        # cadence minimale entre deux commandes
        lim = limites.charger()["commandes"]
        attente = lim["intervalle_min_ms"] / 1000 - (time.monotonic() - self._dernier_envoi)
        if attente > 0:
            time.sleep(attente)
        if c.action != "stop" and self.derniere_mesure and not self.derniere_mesure.get("moteurs_actifs", True):
            return {"id": c.id, "statut": "refusee", "raison": "robot en PANNE : seul stop est autorisé"}
        self._dernier_envoi = time.monotonic()

        if self.api:
            corps = c.message() | {"device_id": self.device_id}
            req = urllib.request.Request(f"{self.api}/api/commandes", data=json.dumps(corps).encode(), method="POST",
                                         headers={"Content-Type": "application/json",
                                                  "X-Cle-Operateur": os.environ.get("CLE_OPERATEUR", "")})
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    c.id = json.load(r)["id"]
            except urllib.error.HTTPError as e:
                return {"id": c.id, "statut": "refusee", "raison": f"API {e.code} : {e.read().decode()[:200]}"}
        else:
            self.client.publish(self._s(protocole.COMMANDE), json.dumps(c.message()), qos=1).wait_for_publish(2)

        if not attendre_ack:
            return {"id": c.id, "statut": "envoyee"}
        fin = time.monotonic() + delai_ack
        with self._cond:
            while c.id not in self._acks and time.monotonic() < fin:
                self._cond.wait(0.1)
            return self._acks.get(c.id, {"id": c.id, "statut": "sans_reponse",
                                         "raison": "pas d'acquittement : robot éteint ou hors ligne ?"})

    def stop(self):
        return self.envoyer("stop", 0, attendre_ack=False)

    def fermer(self):
        try:
            self.stop()
        finally:
            self.client.loop_stop()
            self.client.disconnect()


def options_communes(ap):
    ap.add_argument("--hote", default="localhost", help="courtier MQTT")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--id", default=protocole.DEVICE_ID_DEFAUT, help="identifiant du robot")
    ap.add_argument("--api", help="passer par le BACKEND (ex. http://localhost:8017) ; clé dans $CLE_OPERATEUR")


def afficher_mesure(m: dict | None) -> str:
    if not m:
        return "(aucune mesure reçue)"
    v = m["mesures"]
    return (f"T={v['temperature_c']}°C V={v['vibration_g']}g P={v['pression_pct']}% B={v['batterie_v']}V "
            f"PWM={m.get('pwm')} | {m['etat']} {' '.join(m['pannes'])}")
