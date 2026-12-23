"""Tests des outils statistiques et de la préparation des données."""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from envirohealth.analyse.conseils import generer_conseils  # noqa: E402
from envirohealth.analyse.phases import (  # noqa: E402
    Rapport, ResultatTest, determiner_phase, est_contraire, phrase_sens,
)
from envirohealth.analyse.preparation import besoins_environnement, construire_tableau  # noqa: E402
from envirohealth.langues import utiliser_langue  # noqa: E402
from envirohealth.analyse.statistiques import holm, spearman  # noqa: E402


# ------------------------------------------------------------------ Holm
def test_holm_exemple_connu():
    # Triées : 0,01×3 = 0,03 ; 0,03×2 = 0,06 ; 0,04×1 = 0,04 → relevée à 0,06.
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_holm_plafonne_a_un_et_liste_vide():
    assert holm([0.6, 0.9]) == [1.0, 1.0]
    assert holm([]) == []


def test_holm_est_monotone():
    p = [0.001, 0.2, 0.01, 0.04, 0.5]
    corrigees = holm(p)
    ordre = np.argsort(p)
    valeurs = [corrigees[i] for i in ordre]
    assert valeurs == sorted(valeurs)
    assert all(c >= b for c, b in zip(corrigees, p))


# -------------------------------------------------------------- Spearman
def test_spearman_lien_parfait():
    rho, p, n = spearman([1, 2, 3, 4, 5], [10, 20, 30, 40, 50])
    assert rho == pytest.approx(1.0) and n == 5 and p < 0.05


def test_spearman_ignore_les_valeurs_manquantes():
    rho, _, n = spearman([1, 2, np.nan, 4, 5, 6], [6, 5, 4, np.nan, 2, 1])
    assert n == 4 and rho == pytest.approx(-1.0)


def test_spearman_serie_constante():
    rho, p, n = spearman([1, 1, 1, 1], [1, 2, 3, 4])
    assert math.isnan(rho) and p == 1.0 and n == 4


# ----------------------------------------------------------------- phases
def test_phases():
    assert determiner_phase(0) == "debut"
    assert determiner_phase(9) == "debut"
    assert determiner_phase(10) == "pistes"
    assert determiner_phase(29) == "pistes"
    assert determiner_phase(30) == "analyse"


def test_sens_reel_et_contraire():
    # Air froid : rho négatif = gêne plus forte quand il fait froid (sens attendu).
    assert "colder" in phrase_sens("air_froid", -0.5)   # anglais : langue par défaut
    with utiliser_langue("fr"):
        assert "plus froid" in phrase_sens("air_froid", -0.5)
    assert not est_contraire("air_froid", -0.5)
    # Pollution avec rho négatif : sens contraire, affiché tel quel.
    assert "low" in phrase_sens("pollution", -0.4)
    with utiliser_langue("fr"):
        assert "basses" in phrase_sens("pollution", -0.4)
    assert est_contraire("pollution", -0.4)


def test_conseil_ne_contredit_pas_le_sens():
    resultat = ResultatTest("pollution", "j1", "soupcons", 30, -0.5, 0.001, p_holm=0.004, retenu=True)
    rapport = Rapport("analyse", 30, ["pollution"], resultats_soupcons=[resultat])
    with utiliser_langue("fr"):
        conseils = generer_conseils(rapport)
    assert len(conseils) == 1
    assert "basses" in conseils[0].constat
    assert "limitez les efforts" not in conseils[0].texte
    # Même règle en anglais : le sens réel est affiché, le conseil ne le contredit pas.
    with utiliser_langue("en"):
        conseil = generer_conseils(rapport)[0]
    assert "low" in conseil.constat
    assert "limit outdoor" not in conseil.texte


# ------------------------------------------------------------ préparation
def _journal(dates, lat=34.02, lon=-6.84):
    return pd.DataFrame({
        "date": dates, "gene": "legere", "sommeil": "6_8", "activite": "marche",
        "lieu_nom": "X", "lieu_region": "", "lieu_pays": "", "latitude": lat, "longitude": lon,
    })


def test_besoins_incluent_la_veille_non_notee():
    besoins = besoins_environnement(_journal(["2026-03-10", "2026-03-12"]))
    dates = {b[0] for b in besoins}
    assert dates == {"2026-03-09", "2026-03-10", "2026-03-11", "2026-03-12"}


def test_veille_prise_au_lieu_de_la_veille():
    journal = pd.concat([_journal(["2026-03-10"], 48.85, 2.35), _journal(["2026-03-11"], 34.02, -6.84)])
    environnement = pd.DataFrame([
        {"date": "2026-03-10", "latitude": 48.85, "longitude": 2.35, "pm25": 30.0},
        {"date": "2026-03-10", "latitude": 34.02, "longitude": -6.84, "pm25": 5.0},
        {"date": "2026-03-11", "latitude": 34.02, "longitude": -6.84, "pm25": 12.0},
    ])
    tableau = construire_tableau(journal, environnement).set_index("date")
    assert tableau.loc["2026-03-11", "pm25_j0"] == 12.0
    assert tableau.loc["2026-03-11", "pm25_j1"] == 30.0   # la veille, la personne était à Paris
    assert math.isnan(tableau.loc["2026-03-10", "manque_sommeil_j1"])
