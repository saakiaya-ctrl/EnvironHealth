"""Le mode démo doit trouver le lien PM2.5 de la veille (scénario A) et rien dans le scénario B."""

import sys
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from envirohealth import config  # noqa: E402
from envirohealth.analyse.conseils import generer_conseils  # noqa: E402
from envirohealth.analyse.phases import analyser  # noqa: E402
from envirohealth.analyse.trace import Trace  # noqa: E402
from envirohealth.demo import generer_demo  # noqa: E402
from envirohealth.stockage import Base  # noqa: E402


@pytest.fixture(autouse=True)
def interdire_le_reseau(monkeypatch):
    """Le mode démo ne doit jamais appeler l'API."""
    def refuser(*args, **kwargs):
        raise AssertionError("Appel réseau interdit en mode démo")
    monkeypatch.setattr(requests, "get", refuser)


def _rapport(scenario):
    base = Base(":memory:")
    generer_demo(base, scenario)
    return base, analyser(base, Trace(base))


def test_scenario_a_trouve_pm25_veille_apres_holm():
    base, rapport = _rapport("declencheur")
    assert rapport.n_notes == 30 and rapport.phase == "analyse"

    pm25_veille = next(r for r in rapport.resultats_soupcons
                       if r.facteur == "pollution" and r.decalage == "j1")
    assert pm25_veille.teste
    assert pm25_veille.p_holm < config.SEUIL_P
    assert pm25_veille.rho >= config.SEUIL_RHO
    assert pm25_veille.retenu
    assert not pm25_veille.contraire_attendu

    conseils = generer_conseils(rapport)
    assert any(c.titre == "Pollution (PM2.5)" for c in conseils)
    # La décision est bien notée dans le suivi de l'IA.
    assert (base.lire_trace()["etape"] == "decision").any()


def test_scenario_b_ne_trouve_rien():
    _, rapport = _rapport("aucun_lien")
    assert rapport.phase == "analyse"
    assert any(r.teste for r in rapport.resultats_soupcons + rapport.resultats_autres)
    assert rapport.retenus == []
    assert generer_conseils(rapport) == []


def test_demo_garde_la_meme_signature_sans_dupliquer_la_trace():
    base, _ = _rapport("aucun_lien")
    lignes = len(base.lire_trace())
    analyser(base, Trace(base))  # mêmes données : rien de nouveau dans la trace
    assert len(base.lire_trace()) == lignes
