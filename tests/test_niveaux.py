"""Cases de l'encadré « L'air aujourd'hui » et stockage de la température maximale."""

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from envirohealth.analyse.niveaux import cases_air, evaluer_niveaux, niveau_uv  # noqa: E402
from envirohealth.demo import generer_demo  # noqa: E402
from envirohealth.langues import utiliser_langue  # noqa: E402
from envirohealth.stockage import Base  # noqa: E402

VALEURS_CALMES = {"pm10": 20, "pm25": 8, "temp_min": 12, "temp_max": 19,
                  "humidite": 55, "uv": 3, "pollen": 10}


@pytest.fixture(autouse=True)
def en_francais():
    """Ces tests vérifient les libellés français (l'anglais est la langue par défaut)."""
    with utiliser_langue("fr"):
        yield


def _par_nom(cases):
    return {c.nom: c for c in cases}


def test_six_cases_dans_l_ordre():
    assert [c.nom for c in cases_air(VALEURS_CALMES, {"pollen": True})] == [
        "PM10", "PM2.5", "Température", "Humidité", "Indice UV", "Pollen"]


def test_jour_calme_tout_en_bleu():
    cases = _par_nom(cases_air(VALEURS_CALMES, {"pollen": True}))
    assert all(c.etat == "normal" for c in cases.values())
    assert cases["Température"].valeur == "12 °C / 19 °C"
    assert cases["Humidité"].valeur == "55 %"


def test_depassements_en_orange():
    valeurs = {"pm10": 60, "pm25": 20, "temp_min": 3, "temp_max": 9,
               "humidite": 85, "uv": 7, "pollen": 120}
    cases = _par_nom(cases_air(valeurs, {"pollen": True}))
    assert all(c.etat == "alerte" for c in cases.values())
    assert cases["Température"].valeur == "3 °C / 9 °C"
    assert cases["Indice UV"].statut.startswith("Élevé")


def test_uv_eleve_des_6_echelle_oms():
    assert niveau_uv(5.9) == "Modéré"
    assert niveau_uv(6) == "Élevé"
    assert niveau_uv(8) == "Très élevé"
    assert niveau_uv(11) == "Extrême"
    assert _par_nom(cases_air({"uv": 6}))["Indice UV"].etat == "alerte"
    assert _par_nom(cases_air({"uv": 5}))["Indice UV"].etat == "normal"
    # Le tableau des niveaux applique la même règle (≥ 6).
    ligne_uv = next(l for l in evaluer_niveaux({"uv": 6.0}, []) if l["Facteur"] == "Indice UV (max)")
    assert ligne_uv["Situation"] == "Au-dessus du seuil"


def test_air_sec_en_orange():
    assert _par_nom(cases_air({"humidite": 20}))["Humidité"].etat == "alerte"


def test_pollen_indisponible_en_gris():
    case = _par_nom(cases_air(VALEURS_CALMES, {"pollen": False}))["Pollen"]
    assert case.etat == "indisponible" and case.statut == "Indisponible ici"


def test_valeurs_manquantes():
    cases = _par_nom(cases_air({"temp_min": 4, "temp_max": float("nan")}, {"pollen": True}))
    assert cases["Température"].valeur == "4 °C / —"
    assert cases["PM10"].valeur == "—"


# ------------------------------------------------------------------ stockage
def test_temp_max_enregistree_et_relue():
    base = Base(":memory:")
    base.enregistrer_environnement(pd.DataFrame([
        {"date": "2026-12-17", "latitude": 34.02, "longitude": -6.84, "temp_min": 5.0, "temp_max": 14.0},
        {"date": "2026-12-18", "latitude": 34.02, "longitude": -6.84, "temp_min": 6.0, "temp_max": 15.0},
        {"date": "2026-12-19", "latitude": 48.85, "longitude": 2.35, "temp_min": 1.0, "temp_max": 4.0},
    ]))
    recent = base.environnement_recent(34.02, -6.84, "2026-12-19")
    assert recent["date"] == "2026-12-18" and recent["temp_max"] == 15.0
    assert base.environnement_recent(34.02, -6.84, "2026-12-01") is None


def test_migration_ajoute_temp_max(tmp_path):
    chemin = tmp_path / "ancienne.db"
    ancienne = sqlite3.connect(chemin)
    ancienne.execute("CREATE TABLE environnement (date TEXT, latitude REAL, longitude REAL, pm25 REAL, "
                     "pm10 REAL, pollen REAL, temp_min REAL, temp_moy REAL, humidite REAL, uv REAL, "
                     "provisoire INTEGER NOT NULL DEFAULT 0, recupere_le TEXT NOT NULL, "
                     "PRIMARY KEY (date, latitude, longitude))")
    ancienne.commit()
    ancienne.close()
    base = Base(chemin)
    colonnes = {l["name"] for l in base.connexion.execute("PRAGMA table_info(environnement)")}
    assert "temp_max" in colonnes


def test_demo_a_une_temperature_maximale_coherente():
    base = Base(":memory:")
    generer_demo(base, "declencheur")
    env = base.lire_environnement()
    assert env["temp_max"].notna().all()
    assert (env["temp_max"] > env["temp_min"]).all()
