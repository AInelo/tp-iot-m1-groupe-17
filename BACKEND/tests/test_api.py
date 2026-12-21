"""Routes de l'API (MQTT coupé)."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
CLE = {"X-Device-Key": "cle-test"}
OP = {"X-Cle-Operateur": "operateur-test"}


def mesure(device, **v):
    valeurs = {"temperature_c": 35.0, "vibration_g": 0.3, "pression_pct": 70.0, "batterie_v": 8.5} | v
    return {"device_id": device, "mesures": valeurs, "source": "simulateur"}


def test_sante():
    assert client.get("/api/health").json()["ok"] is True


def test_cle_manquante_401():
    assert client.post("/api/mesures", json=mesure("a1")).status_code == 401


def test_mesure_invalide_422():
    corps = mesure("a2", pression_pct=250)
    assert client.post("/api/mesures", json=corps, headers=CLE).status_code == 422


def test_etat_calcule_par_le_serveur():
    r = client.post("/api/mesures", json=mesure("a3", temperature_c=80), headers=CLE)
    assert r.status_code == 201 and r.json()["etat"] == "PANNE"
    e = client.get("/api/etat", params={"device_id": "a3"}).json()
    assert e["en_ligne"] and e["mesure"]["pannes"] == ["SURCHAUFFE"] and not e["mesure"]["moteurs_actifs"]
    assert client.get("/api/alertes", params={"device_id": "a3"}).json()[0]["type"] == "PANNE"


def test_commande_exige_la_cle_operateur():
    assert client.post("/api/commandes", json={"action": "stop"}).status_code == 401


def test_commande_refusee_si_hors_ligne():
    r = client.post("/api/commandes", json={"device_id": "jamais-vu", "action": "avancer"}, headers=OP)
    assert r.status_code == 409


def test_stop_toujours_accepte():
    r = client.post("/api/commandes", json={"device_id": "jamais-vu", "action": "stop"}, headers=OP)
    assert r.status_code == 202 and r.json()["envoyee"] is False  # MQTT coupé pendant les tests


def test_commande_refusee_en_panne():
    client.post("/api/mesures", json=mesure("a4", vibration_g=3.0), headers=CLE)
    r = client.post("/api/commandes", json={"device_id": "a4", "action": "avancer"}, headers=OP)
    assert r.status_code == 409 and "PANNE" in r.json()["detail"]


def test_commande_bornee_et_cadence_limitee():
    client.post("/api/mesures", json=mesure("a5", batterie_v=9.6), headers=CLE)
    r = client.post("/api/commandes", json={"device_id": "a5", "action": "avancer", "vitesse_pct": 300,
                                            "duree_ms": 99999}, headers=OP)
    assert r.status_code == 202
    j = r.json()
    assert j["vitesse_pct"] == 100 and j["duree_ms"] == 5000 and j["pwm_estime"] == 201
    r2 = client.post("/api/commandes", json={"device_id": "a5", "action": "reculer"}, headers=OP)
    assert r2.status_code == 409


def test_action_inconnue_422():
    assert client.post("/api/commandes", json={"action": "turbo"}, headers=OP).status_code == 422


def test_limites_et_seuils_publics():
    assert client.get("/api/limites").json()["calcule"]["erreurs_coherence"] == []
    assert client.get("/api/seuils").json()["temperature"]["max_c"] == 60.0
    assert len(client.get("/api/scenarios").json()) >= 10
