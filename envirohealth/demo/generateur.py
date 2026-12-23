"""Génération de 30 jours de données fictives (aucun appel réseau).

Deux scénarios :
- "declencheur" : la gêne dépend des PM2.5 de la VEILLE (lien que l'analyse doit trouver) ;
- "aucun_lien"  : la gêne est tirée au hasard, indépendamment de tout facteur.
Une graine fixe rend les résultats identiques d'une exécution à l'autre.
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from .. import config
from ..lieu import Lieu

# Codes des scénarios ; libellés : t("scenario_declencheur"), t("scenario_aucun_lien").
SCENARIOS = ("declencheur", "aucun_lien")

# Noms enregistrés sous forme de codes « @cle », traduits à l'affichage.
LIEU_DEMO = Lieu(nom="@lieu_demo_nom", region="@lieu_demo_region", pays="@lieu_demo_pays",
                 latitude=0.0, longitude=0.0)
SOUPCONS_DEMO = ["pollution", "manque_sommeil", "air_froid"]
GRAINES = {"declencheur": 7, "aucun_lien": 11}

NIVEAUX_GENE = ["aucune", "legere", "moyenne", "forte"]


def _environnement_fictif(rng: np.random.Generator, dates: list[str]) -> pd.DataFrame:
    """Environnement plausible : PM2.5 qui varient d'un jour à l'autre, autres facteurs au hasard."""
    n = len(dates)
    pm25 = np.empty(n)
    pm25[0] = 15
    for i in range(1, n):
        # Un peu de dépendance au jour précédent, comme dans la réalité.
        pm25[i] = 0.3 * pm25[i - 1] + 0.7 * 15 + rng.normal(0, 9)
    pm25 = np.clip(pm25, 2, None)
    # Ordre des tirages conservé : la démo reste identique d'une version à l'autre.
    pm10 = np.clip(pm25 * 1.7 + rng.normal(0, 5, n), 3, None)
    pollen = rng.gamma(1.5, 25, n)
    temp_min = rng.normal(9, 4, n)
    ecart = np.clip(rng.normal(8, 2, n), 2, None)   # écart entre minimale et maximale du jour
    return pd.DataFrame({
        "date": dates,
        "latitude": LIEU_DEMO.latitude,
        "longitude": LIEU_DEMO.longitude,
        "pm25": pm25.round(1),
        "pm10": pm10.round(1),
        "pollen": pollen.round(1),
        "temp_min": temp_min.round(1),
        "temp_moy": (temp_min + ecart / 2).round(1),
        "temp_max": (temp_min + ecart).round(1),
        "humidite": np.clip(rng.normal(65, 12, n), 20, 100).round(1),
        "uv": np.clip(rng.normal(5, 2, n), 0, 11).round(1),
        "provisoire": 0,
    })


def _gene(rng: np.random.Generator, scenario: str, pm25_veille: np.ndarray) -> list[str]:
    n = len(pm25_veille)
    if scenario == "declencheur":
        score = 1.2 + 0.09 * (pm25_veille - 15) + rng.normal(0, 0.5, n)
        codes = np.clip(np.rint(score), 0, 3).astype(int)
    else:
        codes = rng.choice(4, size=n, p=[0.35, 0.35, 0.2, 0.1])
    return [NIVEAUX_GENE[c] for c in codes]


def generer_demo(base, scenario: str = "declencheur", n_jours: int = config.NOTES_POUR_ANALYSE) -> None:
    """Remplit `base` (qui doit être une base de démo) avec un scénario fictif."""
    if scenario not in SCENARIOS:
        raise ValueError(f"Scénario inconnu : {scenario}")
    rng = np.random.default_rng(GRAINES[scenario])

    # n_jours notés se terminant hier, plus un jour d'environnement avant le premier (sa veille).
    fin = date.today() - timedelta(days=1)
    dates = [(fin - timedelta(days=n_jours - i)).isoformat() for i in range(n_jours + 1)]

    environnement = _environnement_fictif(rng, dates)
    pm25_veille = environnement["pm25"].to_numpy()[:-1]   # veille de chaque jour noté
    genes = _gene(rng, scenario, pm25_veille)
    sommeils = rng.choice(list(config.SOMMEIL), size=n_jours, p=[0.25, 0.55, 0.2])
    activites = rng.choice(list(config.ACTIVITE), size=n_jours, p=[0.4, 0.4, 0.2])

    base.tout_effacer()
    base.ecrire_profil("lieu", LIEU_DEMO.vers_dict())
    base.ecrire_profil("disponibilite", {k: True for k in ("pm25", "pm10", "pollen", "uv", "temperature", "humidite")})
    base.ecrire_profil("soupcons", SOUPCONS_DEMO)
    base.ecrire_profil("configuration_terminee", True)
    base.ecrire_profil("scenario_demo", scenario)
    base.enregistrer_environnement(environnement)
    for jour, gene, sommeil, activite in zip(dates[1:], genes, sommeils, activites):
        base.enregistrer_journal(jour, gene, str(sommeil), str(activite), LIEU_DEMO)

    base.ajouter_trace("demo", "trace_demo_generee", {
        "scenario": scenario, "notes": n_jours, "journees_environnement": len(environnement),
        "soupcons": SOUPCONS_DEMO, "graine": GRAINES[scenario], "appel_api": False,
    })
