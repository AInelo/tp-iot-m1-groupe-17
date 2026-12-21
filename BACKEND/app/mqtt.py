"""Pont MQTT : écoute vehicule/+/mesures, /connexion, /ack et publie les commandes."""
import json
import logging
import threading

import paho.mqtt.client as mqtt

from vehicule_commun import protocole

from .config import Config
from .service import Service

log = logging.getLogger("mqtt")


class PontMQTT:
    def __init__(self, config: Config, service: Service):
        self.config = config
        self.service = service
        self.connecte = threading.Event()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="backend-vehicule")
        if config.mqtt_utilisateur:
            self.client.username_pw_set(config.mqtt_utilisateur, config.mqtt_mot_de_passe)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = lambda *a: self.connecte.clear()
        self.client.on_message = self._on_message
        self.client.reconnect_delay_set(1, 30)
        service.publier = self.publier

    def demarrer(self) -> None:
        self.client.connect_async(self.config.mqtt_hote, self.config.mqtt_port, keepalive=60)
        self.client.loop_start()

    def arreter(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()

    def _on_connect(self, client, _userdata, _flags, code, _props):
        if code.is_failure:
            log.error("Connexion MQTT refusée : %s", code)
            return
        p = protocole.PREFIXE
        client.subscribe([(f"{p}/+/{protocole.MESURES}", 0), (f"{p}/+/{protocole.CONNEXION}", 1),
                          (f"{p}/+/{protocole.ACQUITTEMENT}", 1)])
        self.connecte.set()
        log.info("MQTT connecté à %s:%s", self.config.mqtt_hote, self.config.mqtt_port)

    def _on_message(self, _client, _userdata, msg):
        try:
            _, device_id, canal = msg.topic.split("/", 2)
            texte = msg.payload.decode("utf-8")
            if canal == protocole.CONNEXION:
                self.service.connexion(device_id, texte.strip().strip('"'))
                return
            brut = json.loads(texte)
            if canal == protocole.MESURES:
                brut.setdefault("device_id", device_id)
                if brut["device_id"] != device_id:
                    raise ValueError("device_id différent du sujet")
                self.service.recevoir_mesure(brut, "mqtt")
            elif canal == protocole.ACQUITTEMENT:
                self.service.acquittement(brut)
        except Exception as e:  # un message invalide ne doit jamais arrêter le pont
            log.warning("Message ignoré sur %s : %s", msg.topic, e)

    def publier(self, sujet: str, contenu: dict, qos: int) -> bool:
        if not self.connecte.is_set():
            return False
        r = self.client.publish(sujet, json.dumps(contenu, separators=(",", ":")), qos=qos)
        return r.rc == mqtt.MQTT_ERR_SUCCESS
