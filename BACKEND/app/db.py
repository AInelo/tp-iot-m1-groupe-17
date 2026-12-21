"""Stockage SQLite. Une seule connexion protégée par un verrou (appelée depuis l'API et le fil MQTT)."""
import json
import sqlite3
import threading
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS mesures (
  id INTEGER PRIMARY KEY, device_id TEXT NOT NULL, source TEXT, transport TEXT, seq INTEGER,
  recu_a TEXT NOT NULL,
  temperature_c REAL, vibration_g REAL, pression_pct REAL, batterie_v REAL,
  etat TEXT, pannes TEXT, message TEXT, moteurs_actifs INTEGER, pwm TEXT
);
CREATE INDEX IF NOT EXISTS idx_mesures_device ON mesures(device_id, id);
CREATE TABLE IF NOT EXISTS alertes (
  id INTEGER PRIMARY KEY, device_id TEXT NOT NULL, cree_a TEXT NOT NULL,
  type TEXT NOT NULL, pannes TEXT, message TEXT, envoyee INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS commandes (
  id TEXT PRIMARY KEY, device_id TEXT NOT NULL, cree_a TEXT NOT NULL,
  action TEXT, vitesse_pct INTEGER, duree_ms INTEGER, ajustements TEXT,
  statut TEXT, raison TEXT, acquittee_a TEXT
);
CREATE TABLE IF NOT EXISTS connexions (
  device_id TEXT PRIMARY KEY, statut TEXT, depuis TEXT
);
"""


def maintenant() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Base:
    def __init__(self, chemin: str):
        self._cx = sqlite3.connect(chemin, check_same_thread=False)
        self._cx.row_factory = sqlite3.Row
        self._verrou = threading.Lock()
        with self._verrou:
            self._cx.executescript(SCHEMA)

    def _exec(self, sql: str, params=()) -> list[dict]:
        with self._verrou:
            cur = self._cx.execute(sql, params)
            self._cx.commit()
            return [dict(r) for r in cur.fetchall()]

    # --- mesures
    def ajouter_mesure(self, m: dict) -> None:
        v = m["mesures"]
        self._exec(
            "INSERT INTO mesures (device_id, source, transport, seq, recu_a, temperature_c, vibration_g,"
            " pression_pct, batterie_v, etat, pannes, message, moteurs_actifs, pwm)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (m["device_id"], m.get("source"), m.get("transport"), m.get("seq"), m["recu_a"],
             v.get("temperature_c"), v.get("vibration_g"), v.get("pression_pct"), v.get("batterie_v"),
             m["etat"], json.dumps(m["pannes"]), m["message"], int(m["moteurs_actifs"]),
             json.dumps(m.get("pwm")) if m.get("pwm") is not None else None))

    @staticmethod
    def _decoder(r: dict) -> dict:
        r["pannes"] = json.loads(r["pannes"] or "[]")
        r["pwm"] = json.loads(r["pwm"]) if r.get("pwm") else None
        r["moteurs_actifs"] = bool(r["moteurs_actifs"])
        return r

    def derniere_mesure(self, device_id: str) -> dict | None:
        r = self._exec("SELECT * FROM mesures WHERE device_id=? ORDER BY id DESC LIMIT 1", (device_id,))
        return self._decoder(r[0]) if r else None

    def historique(self, device_id: str, limite: int) -> list[dict]:
        r = self._exec("SELECT * FROM mesures WHERE device_id=? ORDER BY id DESC LIMIT ?", (device_id, limite))
        return [self._decoder(x) for x in reversed(r)]

    # --- alertes
    def ajouter_alerte(self, a: dict) -> int:
        self._exec("INSERT INTO alertes (device_id, cree_a, type, pannes, message, envoyee) VALUES (?,?,?,?,?,?)",
                   (a["device_id"], a["cree_a"], a["type"], json.dumps(a["pannes"]), a["message"], int(a["envoyee"])))
        return self._exec("SELECT last_insert_rowid() AS id")[0]["id"]

    def alertes(self, limite: int, device_id: str | None = None) -> list[dict]:
        if device_id:
            r = self._exec("SELECT * FROM alertes WHERE device_id=? ORDER BY id DESC LIMIT ?", (device_id, limite))
        else:
            r = self._exec("SELECT * FROM alertes ORDER BY id DESC LIMIT ?", (limite,))
        for x in r:
            x["pannes"] = json.loads(x["pannes"] or "[]")
            x["envoyee"] = bool(x["envoyee"])
        return r

    # --- commandes
    def ajouter_commande(self, c: dict) -> None:
        self._exec("INSERT INTO commandes (id, device_id, cree_a, action, vitesse_pct, duree_ms, ajustements, statut)"
                   " VALUES (?,?,?,?,?,?,?,?)",
                   (c["id"], c["device_id"], c["cree_a"], c["action"], c["vitesse_pct"], c["duree_ms"],
                    json.dumps(c["ajustements"]), c["statut"]))

    def acquitter_commande(self, cid: str, statut: str, raison: str) -> None:
        self._exec("UPDATE commandes SET statut=?, raison=?, acquittee_a=? WHERE id=?", (statut, raison, maintenant(), cid))

    def commandes(self, limite: int, device_id: str) -> list[dict]:
        r = self._exec("SELECT * FROM commandes WHERE device_id=? ORDER BY cree_a DESC LIMIT ?", (device_id, limite))
        for x in r:
            x["ajustements"] = json.loads(x["ajustements"] or "[]")
        return r

    def derniere_commande_a(self, device_id: str) -> str | None:
        r = self._exec("SELECT cree_a FROM commandes WHERE device_id=? ORDER BY cree_a DESC LIMIT 1", (device_id,))
        return r[0]["cree_a"] if r else None

    # --- connexion (testament MQTT)
    def connexion(self, device_id: str, statut: str | None = None) -> dict | None:
        if statut:
            self._exec("INSERT INTO connexions (device_id, statut, depuis) VALUES (?,?,?)"
                       " ON CONFLICT(device_id) DO UPDATE SET statut=excluded.statut, depuis=excluded.depuis",
                       (device_id, statut, maintenant()))
        r = self._exec("SELECT * FROM connexions WHERE device_id=?", (device_id,))
        return r[0] if r else None
