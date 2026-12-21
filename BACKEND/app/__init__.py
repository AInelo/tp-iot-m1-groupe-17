"""API du véhicule : reçoit les mesures (MQTT ou HTTP), les stocke, alerte, relaie les commandes."""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE / "shared") not in sys.path:
    sys.path.insert(0, str(RACINE / "shared"))
