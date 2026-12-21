"""Réglages lus dans les variables d'environnement (fichier .env en local)."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def _charger_env(chemin: Path) -> None:
    """Lecteur minimal de .env : CLE=valeur, sans écraser l'environnement existant."""
    if not chemin.exists():
        return
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            cle, valeur = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), valeur.strip())


def _liste(nom: str, defaut: str = "") -> list[str]:
    return [x.strip() for x in os.environ.get(nom, defaut).split(",") if x.strip()]


@dataclass
class Config:
    base_de_donnees: str = field(default_factory=lambda: os.environ.get("BASE_DE_DONNEES", "./vehicule.db"))
    cors_origins: list[str] = field(default_factory=lambda: _liste("CORS_ORIGINS", "http://localhost:3017"))
    cles_appareils: list[str] = field(default_factory=lambda: _liste("CLES_APPAREILS"))
    cle_operateur: str = field(default_factory=lambda: os.environ.get("CLE_OPERATEUR", ""))
    mqtt_actif: bool = field(default_factory=lambda: os.environ.get("MQTT_ACTIF", "1") == "1")
    mqtt_hote: str = field(default_factory=lambda: os.environ.get("MQTT_HOTE", "localhost"))
    mqtt_port: int = field(default_factory=lambda: int(os.environ.get("MQTT_PORT", "1883")))
    mqtt_utilisateur: str = field(default_factory=lambda: os.environ.get("MQTT_UTILISATEUR", ""))
    mqtt_mot_de_passe: str = field(default_factory=lambda: os.environ.get("MQTT_MOT_DE_PASSE", ""))
    hors_ligne_s: int = field(default_factory=lambda: int(os.environ.get("HORS_LIGNE_S", "20")))
    alerte_rappel_s: int = field(default_factory=lambda: int(os.environ.get("ALERTE_RAPPEL_S", "300")))
    telegram_token: str = field(default_factory=lambda: os.environ.get("TELEGRAM_BOT_TOKEN", ""))
    telegram_chat_id: str = field(default_factory=lambda: os.environ.get("TELEGRAM_CHAT_ID", ""))


def charger_config() -> Config:
    _charger_env(Path(__file__).resolve().parents[1] / ".env")
    return Config()
