"""Les limites matérielles ne peuvent pas être dépassées."""
import pytest

import app  # noqa: F401
from vehicule_commun import limites

LIM = limites.charger()


def test_fichier_coherent():
    assert limites.verifier_coherence() == []


@pytest.mark.parametrize("v_bat", [None, 0, 5.0, 6.6, 7.0, 8.0, 9.0, 9.6, 9.9, 12.0, 50.0])
def test_tension_moteur_jamais_au_dessus_du_maximum(v_bat):
    m = LIM["moteurs"]
    pwm = limites.pwm_autorise(v_bat)
    assert 0 <= pwm <= m["pwm_max"]
    v_reelle = v_bat if v_bat and v_bat <= LIM["alimentation"]["tension_max_v"] * 1.2 else LIM["alimentation"]["tension_max_v"]
    assert (v_reelle - m["chute_l298n_v"]) * pwm / 255 <= m["tension_max_v"] + 0.03


@pytest.mark.parametrize("vitesse", [-50, 0, 1, 50, 100, 150, 10_000])
def test_vitesse_bornee(vitesse):
    pwm = limites.vitesse_vers_pwm(vitesse, 9.6)
    assert 0 <= pwm <= limites.pwm_autorise(9.6)
    assert (pwm == 0) == (vitesse <= 0)


def test_commande_hors_bornes_ramenee():
    c = limites.valider_commande({"action": "avancer", "vitesse_pct": 999, "duree_ms": 600_000})
    assert c.vitesse_pct == 100 and c.duree_ms == LIM["commandes"]["duree_max_ms"]
    assert len(c.ajustements) == 2


def test_stop_toujours_accepte_et_neutre():
    c = limites.valider_commande({"action": "stop", "vitesse_pct": 100, "duree_ms": 9999})
    assert (c.vitesse_pct, c.duree_ms) == (0, 0)


@pytest.mark.parametrize("brute", [{"action": "turbo"}, {}, {"action": "avancer", "vitesse_pct": "vite"},
                                   {"action": "avancer", "vitesse_pct": float("nan")}, "avancer"])
def test_commande_invalide_refusee(brute):
    with pytest.raises(limites.CommandeRefusee):
        limites.valider_commande(brute)
