"""Code Python commun à BACKEND, EMULATION et SIMULATION : limites, diagnostic, protocole.

Usage depuis un autre dossier du dépôt :
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[N] / "shared"))
    from vehicule_commun import limites, diagnostic, protocole
"""
from pathlib import Path

DOSSIER_SHARED = Path(__file__).resolve().parent.parent
