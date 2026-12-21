#!/usr/bin/env python3
"""Rejoue shared/scenarios.json contre le BACKEND (POST /api/mesures, clé dans $CLE_APPAREIL)
et vérifie l'état calculé par le serveur. Ne touche pas aux moteurs.

Usage : CLE_APPAREIL=... python rejouer_scenarios.py [--api http://localhost:8017]
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

from commun import diagnostic  # noqa: F401  (ajoute shared/ au chemin)
from vehicule_commun import DOSSIER_SHARED


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", default="http://localhost:8017")
    ap.add_argument("--id", default="scenarios")
    a = ap.parse_args()
    scenarios = json.loads((DOSSIER_SHARED / "scenarios.json").read_text(encoding="utf-8"))["scenarios"]
    echecs = 0
    for s in scenarios:
        corps = {"device_id": a.id, "mesures": s["mesures"], "source": "simulateur"}
        req = urllib.request.Request(f"{a.api.rstrip('/')}/api/mesures", data=json.dumps(corps).encode(), method="POST",
                                     headers={"Content-Type": "application/json",
                                              "X-Device-Key": os.environ.get("CLE_APPAREIL", "")})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                rep = json.load(r)
        except urllib.error.HTTPError as e:
            sys.exit(f"API {e.code} : {e.read().decode()[:200]}")
        ok = rep["etat"] == s["attendu"]["etat"] and rep["pannes"] == s["attendu"]["pannes"]
        echecs += not ok
        print(f"{'OK   ' if ok else 'ECHEC'} {s['nom']:<20} {rep['etat']:<7} {', '.join(rep['pannes'])}")
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    main()
