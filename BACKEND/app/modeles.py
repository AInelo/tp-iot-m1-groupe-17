"""Formats d'entrée validés (shared/contrat_mesure.schema.json)."""
from typing import Literal

from pydantic import BaseModel, Field

Panne = Literal["CAPTEUR_HS", "SURCHAUFFE", "VIBRATION", "BATTERIE_FAIBLE", "PRESSION_BASSE"]


class Valeurs(BaseModel):
    temperature_c: float | None
    vibration_g: float | None = Field(ge=0)
    pression_pct: float | None = Field(ge=0, le=100)
    batterie_v: float | None = Field(ge=0)


class Mesure(BaseModel):
    device_id: str = Field(pattern=r"^[a-z0-9-]{1,32}$")
    seq: int | None = Field(default=None, ge=0)
    uptime_ms: int | None = Field(default=None, ge=0)
    mesures: Valeurs
    etat: Literal["OK", "ALERTE", "PANNE"] | None = None
    pannes: list[Panne] | None = None
    message: str | None = None
    moteurs_actifs: bool | None = None
    pwm: list[int] | None = Field(default=None, min_length=2, max_length=2)
    source: Literal["esp32", "wokwi", "emulation", "simulateur"] = "esp32"


class CommandeEntree(BaseModel):
    device_id: str = Field(default="robot-17", pattern=r"^[a-z0-9-]{1,32}$")
    action: str
    vitesse_pct: float | None = None
    duree_ms: float | None = None
