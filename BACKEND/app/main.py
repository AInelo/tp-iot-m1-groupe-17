"""API FastAPI. Lancement : uvicorn app.main:app --reload --port 8017"""
import hmac
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from vehicule_commun import DOSSIER_SHARED, limites, protocole

from .config import charger_config
from .db import Base
from .modeles import CommandeEntree
from .service import Service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s")

config = charger_config()
service = Service(config, Base(config.base_de_donnees))
pont = None


@asynccontextmanager
async def cycle_de_vie(_app: FastAPI):
    global pont
    if config.mqtt_actif:
        from .mqtt import PontMQTT
        pont = PontMQTT(config, service)
        pont.demarrer()
    yield
    if pont:
        pont.arreter()


app = FastAPI(title="API véhicule IoT – groupe 17", lifespan=cycle_de_vie)
app.add_middleware(CORSMiddleware, allow_origins=config.cors_origins, allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type", "X-Device-Key", "X-Cle-Operateur"])

DEVICE = Query(protocole.DEVICE_ID_DEFAUT, pattern=r"^[a-z0-9-]{1,32}$")


def _cle_valide(donnee: str | None, attendues: list[str]) -> bool:
    return bool(donnee) and any(hmac.compare_digest(donnee, c) for c in attendues if c)


@app.get("/api/health")
def sante():
    return {"ok": True, "mqtt": bool(pont and pont.connecte.is_set()), "mqtt_actif": config.mqtt_actif}


@app.post("/api/mesures", status_code=201)
def poster_mesure(corps: dict, x_device_key: str | None = Header(default=None)):
    """Envoi HTTP de secours, quand MQTT n'est pas disponible."""
    if not _cle_valide(x_device_key, config.cles_appareils):
        raise HTTPException(401, "clé d'appareil manquante ou invalide (X-Device-Key)")
    try:
        ligne = service.recevoir_mesure(corps, "http")
    except ValidationError as e:
        raise HTTPException(422, json.loads(e.json(include_url=False)))
    return {"etat": ligne["etat"], "pannes": ligne["pannes"], "message": ligne["message"]}


@app.get("/api/etat")
def etat(device_id: str = DEVICE):
    return service.etat(device_id)


@app.get("/api/historique")
def historique(device_id: str = DEVICE, limite: int = Query(200, ge=1, le=2000)):
    return service.base.historique(device_id, limite)


@app.get("/api/alertes")
def alertes(limite: int = Query(50, ge=1, le=500), device_id: str | None = None):
    return service.base.alertes(limite, device_id)


@app.get("/api/commandes")
def commandes(device_id: str = DEVICE, limite: int = Query(20, ge=1, le=200)):
    return service.base.commandes(limite, device_id)


@app.post("/api/commandes", status_code=202)
def commander(corps: CommandeEntree, x_cle_operateur: str | None = Header(default=None)):
    if not _cle_valide(x_cle_operateur, [config.cle_operateur]):
        raise HTTPException(401, "clé opérateur manquante ou invalide (X-Cle-Operateur)")
    try:
        return service.commander(corps.model_dump(exclude_none=True))
    except limites.CommandeRefusee as e:
        raise HTTPException(422, str(e))
    except PermissionError as e:
        raise HTTPException(409, str(e))


@app.get("/api/limites")
def get_limites():
    lim = limites.charger()
    return {**lim, "calcule": {"pwm_autorise_piles_max": limites.pwm_autorise(None),
                               "erreurs_coherence": limites.verifier_coherence()}}


@app.get("/api/seuils")
def get_seuils():
    return json.loads((DOSSIER_SHARED / "seuils.json").read_text(encoding="utf-8"))


@app.get("/api/scenarios")
def get_scenarios():
    return json.loads((DOSSIER_SHARED / "scenarios.json").read_text(encoding="utf-8"))["scenarios"]
