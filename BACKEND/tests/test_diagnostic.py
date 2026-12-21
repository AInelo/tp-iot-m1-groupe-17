"""Rejoue shared/scenarios.json : même attendu pour le firmware et le serveur."""
import json

import pytest

import app  # noqa: F401  (ajoute shared/ au chemin)
from vehicule_commun import DOSSIER_SHARED, diagnostic

SCENARIOS = json.loads((DOSSIER_SHARED / "scenarios.json").read_text(encoding="utf-8"))["scenarios"]


@pytest.mark.parametrize("s", SCENARIOS, ids=[s["nom"] for s in SCENARIOS])
def test_scenario(s):
    r = diagnostic.diagnostiquer(s["mesures"])
    assert r["etat"] == s["attendu"]["etat"]
    assert r["pannes"] == s["attendu"]["pannes"]
    assert r["moteurs_actifs"] == s["attendu"]["moteurs_actifs"]


def test_message_principal_de_la_panne_la_plus_grave():
    r = diagnostic.diagnostiquer({"temperature_c": 80, "vibration_g": 0.2, "pression_pct": 5, "batterie_v": 8.5})
    assert r["message"].startswith("Moteur trop chaud")
    assert len(r["messages"]) == 2
