"""Configuration des tests : base temporaire, MQTT coupé, clés de test."""
import os
import sys
import tempfile
from pathlib import Path

os.environ.update({
    "BASE_DE_DONNEES": str(Path(tempfile.mkdtemp()) / "test.db"),
    "MQTT_ACTIF": "0",
    "CLES_APPAREILS": "cle-test",
    "CLE_OPERATEUR": "operateur-test",
    "TELEGRAM_BOT_TOKEN": "",
})
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
