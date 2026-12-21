"""Anti-répétition : OK -> PANNE (x10) -> OK donne exactement 2 alertes."""
from app.alertes import GestionnaireAlertes

NORMAL = {"temperature_c": 35, "vibration_g": 0.2, "pression_pct": 70, "batterie_v": 8.5}


class Horloge:
    t = 0.0

    def __call__(self):
        return self.t


def test_une_alerte_par_panne_puis_resolu():
    g = GestionnaireAlertes(rappel_s=300, horloge=Horloge())
    sorties = g.traiter("r", [], "", NORMAL)
    for _ in range(10):
        sorties += g.traiter("r", ["SURCHAUFFE"], "chaud", NORMAL)
    sorties += g.traiter("r", [], "", NORMAL)
    assert [a["type"] for a in sorties] == ["PANNE", "RESOLU"]


def test_rappel_apres_le_delai():
    h = Horloge()
    g = GestionnaireAlertes(rappel_s=300, horloge=h)
    types = [a["type"] for a in g.traiter("r", ["VIBRATION"], "v", NORMAL)]
    h.t = 299
    types += [a["type"] for a in g.traiter("r", ["VIBRATION"], "v", NORMAL)]
    h.t = 301
    types += [a["type"] for a in g.traiter("r", ["VIBRATION"], "v", NORMAL)]
    assert types == ["PANNE", "RAPPEL"]


def test_nouvelle_panne_pendant_une_autre():
    g = GestionnaireAlertes(rappel_s=300, horloge=Horloge())
    g.traiter("r", ["PRESSION_BASSE"], "p", NORMAL)
    a = g.traiter("r", ["PRESSION_BASSE", "SURCHAUFFE"], "t", NORMAL)
    assert len(a) == 1 and a[0]["pannes"] == ["SURCHAUFFE"]
