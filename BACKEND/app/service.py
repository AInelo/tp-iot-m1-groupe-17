"""Traitement commun aux mesures reçues par MQTT et par HTTP."""
import logging
import uuid
from datetime import datetime, timezone

from vehicule_commun import diagnostic, limites, protocole

from . import telegram
from .alertes import GestionnaireAlertes
from .config import Config
from .db import Base, maintenant
from .modeles import Mesure

log = logging.getLogger("service")


class Service:
    def __init__(self, config: Config, base: Base):
        self.config = config
        self.base = base
        self.alertes = GestionnaireAlertes(config.alerte_rappel_s)
        self.publier = None  # fixé par le pont MQTT : publier(sujet, dict, qos)

    # --- mesures
    def recevoir_mesure(self, brute: dict, transport: str) -> dict:
        m = Mesure.model_validate(brute)
        valeurs = m.mesures.model_dump()
        # Le serveur refait toujours le diagnostic : il fait foi pour les alertes.
        d = diagnostic.diagnostiquer(valeurs)
        if m.etat and m.etat != d["etat"]:
            log.warning("%s : l'appareil annonce %s, le serveur calcule %s", m.device_id, m.etat, d["etat"])
        ligne = {"device_id": m.device_id, "source": m.source, "transport": transport, "seq": m.seq,
                 "recu_a": maintenant(), "mesures": valeurs, "etat": d["etat"], "pannes": d["pannes"],
                 "message": d["message"],
                 "moteurs_actifs": m.moteurs_actifs if m.moteurs_actifs is not None else d["moteurs_actifs"],
                 "pwm": m.pwm}
        self.base.ajouter_mesure(ligne)
        for a in self.alertes.traiter(m.device_id, d["pannes"], d["message"], valeurs):
            a["cree_a"] = maintenant()
            a["envoyee"] = telegram.envoyer(self.config.telegram_token, self.config.telegram_chat_id, a["message"])
            self.base.ajouter_alerte(a)
        return ligne

    def connexion(self, device_id: str, statut: str) -> None:
        if statut in ("en_ligne", "hors_ligne"):
            self.base.connexion(device_id, statut)

    def acquittement(self, brut: dict) -> None:
        if isinstance(brut, dict) and brut.get("id"):
            self.base.acquitter_commande(str(brut["id"]), str(brut.get("statut", "?"))[:20],
                                         str(brut.get("raison", ""))[:200])

    # --- état
    def etat(self, device_id: str) -> dict:
        m = self.base.derniere_mesure(device_id)
        cx = self.base.connexion(device_id)
        age = None
        if m:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(m["recu_a"])).total_seconds()
        en_ligne = age is not None and age < self.config.hors_ligne_s and not (cx and cx["statut"] == "hors_ligne"
                                                                                and cx["depuis"] > m["recu_a"])
        messages = diagnostic.diagnostiquer({k: m[k] for k in diagnostic.NOMS_CAPTEURS})["messages"] if m else []
        return {"device_id": device_id, "mesure": m, "age_s": age, "en_ligne": en_ligne,
                "connexion": cx, "messages": messages,
                "pwm_autorise": limites.pwm_autorise(m["batterie_v"] if m else None)}

    # --- commandes
    def commander(self, brute: dict) -> dict:
        """Valide, borne et relaie une commande. Lève CommandeRefusee ou PermissionError."""
        device_id = brute.get("device_id") or protocole.DEVICE_ID_DEFAUT
        c = limites.valider_commande(brute)
        lim = limites.charger()["commandes"]
        if c.action != "stop":
            e = self.etat(device_id)
            if lim["arret_si_hors_ligne"] and not e["en_ligne"]:
                raise PermissionError(f"{device_id} est hors ligne : commande de mouvement refusée")
            if e["mesure"] and not e["mesure"]["moteurs_actifs"]:
                raise PermissionError(f"{device_id} est en PANNE : seul « stop » est accepté")
            derniere = self.base.derniere_commande_a(device_id)
            if derniere:
                ecart = (datetime.now(timezone.utc) - datetime.fromisoformat(derniere)).total_seconds() * 1000
                if ecart < lim["intervalle_min_ms"]:
                    raise PermissionError(f"trop rapide : attendre {lim['intervalle_min_ms']} ms entre deux commandes")
        c.id = c.id or uuid.uuid4().hex[:12]
        envoyee = False
        if self.publier:
            envoyee = self.publier(protocole.sujet(device_id, protocole.COMMANDE), c.message(), 1)
        self.base.ajouter_commande({"id": c.id, "device_id": device_id, "cree_a": maintenant(), "action": c.action,
                                    "vitesse_pct": c.vitesse_pct, "duree_ms": c.duree_ms,
                                    "ajustements": c.ajustements, "statut": "envoyee" if envoyee else "non_envoyee"})
        bat = (self.base.derniere_mesure(device_id) or {}).get("batterie_v")
        return {**c.message(), "device_id": device_id, "ajustements": c.ajustements, "envoyee": envoyee,
                "pwm_estime": limites.vitesse_vers_pwm(c.vitesse_pct, bat)}
