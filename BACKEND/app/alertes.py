"""Alertes sur changement d'état, sans répétition (scénarios 9 et 10).

- nouvelle panne (code absent jusque-là) -> une alerte PANNE ;
- panne qui continue -> rien, sauf un RAPPEL après alerte_rappel_s ;
- retour à la normale après un état != OK -> une alerte RESOLU.
"""
import threading
import time

from vehicule_commun.diagnostic import GRAVITE

LIBELLES = {"CAPTEUR_HS": "Capteur hors service", "SURCHAUFFE": "Surchauffe", "VIBRATION": "Vibrations anormales",
            "BATTERIE_FAIBLE": "Batterie faible", "PRESSION_BASSE": "Pression basse"}


class GestionnaireAlertes:
    def __init__(self, rappel_s: int, horloge=time.monotonic):
        self.rappel_s = rappel_s
        self.horloge = horloge
        self._actives: dict[str, set[str]] = {}
        self._derniere: dict[str, float] = {}
        self._verrou = threading.Lock()

    def traiter(self, device_id: str, pannes: list[str], message: str, mesures: dict) -> list[dict]:
        """Renvoie les alertes à émettre (0, 1 ou 2) pour cette mesure."""
        with self._verrou:
            avant = self._actives.get(device_id, set())
            maintenant = set(pannes)
            t = self.horloge()
            sorties = []
            nouvelles = maintenant - avant
            if nouvelles:
                sorties.append(("PANNE", sorted(nouvelles, key=lambda c: -GRAVITE[c])))
            elif maintenant and t - self._derniere.get(device_id, t) >= self.rappel_s:
                sorties.append(("RAPPEL", sorted(maintenant, key=lambda c: -GRAVITE[c])))
            elif avant and not maintenant:
                sorties.append(("RESOLU", sorted(avant, key=lambda c: -GRAVITE[c])))
            self._actives[device_id] = maintenant
            if sorties:
                self._derniere[device_id] = t
        return [{"device_id": device_id, "type": typ, "pannes": codes,
                 "message": self.texte(device_id, typ, codes, message, mesures)} for typ, codes in sorties]

    @staticmethod
    def texte(device_id: str, typ: str, codes: list[str], message: str, mesures: dict) -> str:
        noms = ", ".join(LIBELLES.get(c, c) for c in codes)
        if typ == "RESOLU":
            return f"✅ {device_id} – RÉSOLU\n{noms} : retour à la normale."
        m = mesures
        valeurs = (f"T={m.get('temperature_c')} °C · V={m.get('vibration_g')} g · "
                   f"P={m.get('pression_pct')} % · B={m.get('batterie_v')} V")
        tete = "🚨" if typ == "PANNE" else "⏰"
        return f"{tete} {device_id} – {typ}\n{noms}\n{valeurs}\n→ {message}"
