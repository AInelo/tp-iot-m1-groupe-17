"""Envoi des alertes sur Telegram. Sans jeton configuré : journal seulement."""
import json
import logging
import urllib.request

log = logging.getLogger("telegram")


def envoyer(token: str, chat_id: str, texte: str) -> bool:
    if not token or not chat_id:
        log.info("Alerte (Telegram non configuré) : %s", texte.replace("\n", " | "))
        return False
    corps = json.dumps({"chat_id": chat_id, "text": texte}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=corps,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status == 200
    except OSError as e:
        log.warning("Échec de l'envoi Telegram : %s", e)
        return False
