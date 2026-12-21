"""Sujets MQTT et formats des messages (voir BACKEND/PROTOCOLES.md)."""

DEVICE_ID_DEFAUT = "robot-17"
PREFIXE = "vehicule"


def sujet(device_id: str, canal: str) -> str:
    """vehicule/<device_id>/<canal>"""
    return f"{PREFIXE}/{device_id}/{canal}"


# Véhicule -> serveur
MESURES = "mesures"        # QoS 0, toutes les periode_envoi_ms
CONNEXION = "connexion"    # QoS 1, retenu : "en_ligne" / "hors_ligne" (testament MQTT)
ACQUITTEMENT = "ack"       # QoS 1 : réponse à une commande (executee / refusee / ajustee)

# Serveur ou PC -> véhicule
COMMANDE = "commande"      # QoS 1 : {"id", "action", "vitesse_pct", "duree_ms"}
EMULATION = "emulation"    # QoS 1 : injection de pannes, uniquement pour le robot virtuel

SOURCES = ("esp32", "wokwi", "emulation", "simulateur")
