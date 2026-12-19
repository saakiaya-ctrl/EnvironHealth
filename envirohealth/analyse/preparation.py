"""Préparation du tableau d'analyse : un jour noté par ligne, valeurs du jour même et de la veille.

Règle de lieu : l'environnement d'un jour est pris au lieu où la personne était ce jour-là.
Pour la veille d'un jour noté :
- si la veille est aussi notée, on prend le lieu de la veille ;
- sinon, on prend le lieu du jour noté (meilleure estimation disponible).
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from .. import config


def _veille(jour: str) -> str:
    return (date.fromisoformat(jour) - timedelta(days=1)).isoformat()


def _lieux_par_jour(journal: pd.DataFrame) -> dict[str, tuple[float, float]]:
    return {
        ligne.date: (round(float(ligne.latitude), 2), round(float(ligne.longitude), 2))
        for ligne in journal.itertuples()
    }


def besoins_environnement(journal: pd.DataFrame) -> set[tuple[str, float, float]]:
    """Journées d'environnement nécessaires : (date, latitude, longitude),
    pour chaque jour noté et pour sa veille (même si la veille n'est pas notée)."""
    lieux = _lieux_par_jour(journal)
    besoins = set()
    for jour, lieu in lieux.items():
        besoins.add((jour, *lieu))
        veille = _veille(jour)
        besoins.add((veille, *lieux.get(veille, lieu)))
    return besoins


def construire_tableau(journal: pd.DataFrame, environnement: pd.DataFrame) -> pd.DataFrame:
    """Construit le tableau d'analyse.

    Colonnes : date, gene (0-3), puis pour chaque facteur `<colonne>_j0` (jour même)
    et `<colonne>_j1` (veille). Les valeurs absentes valent NaN.
    """
    colonnes_env = [f.colonne for f in config.FACTEURS.values() if f.source == "environnement"]
    if journal.empty:
        return pd.DataFrame(columns=["date", "gene"])

    # Index de l'environnement par (date, lat, lon).
    index_env = {}
    for ligne in environnement.to_dict("records"):
        cle = (ligne["date"], round(float(ligne["latitude"]), 2), round(float(ligne["longitude"]), 2))
        index_env[cle] = ligne

    # Valeurs personnelles codées numériquement, par jour.
    personnel = {
        ligne.date: {
            "manque_sommeil": config.SOMMEIL.get(ligne.sommeil, np.nan),
            "activite": config.ACTIVITE.get(ligne.activite, np.nan),
        }
        for ligne in journal.itertuples()
    }
    lieux = _lieux_par_jour(journal)

    lignes = []
    for ligne in journal.itertuples():
        jour = ligne.date
        veille = _veille(jour)
        env_j0 = index_env.get((jour, *lieux[jour]), {})
        env_j1 = index_env.get((veille, *lieux.get(veille, lieux[jour])), {})
        resultat = {"date": jour, "gene": config.GENE.get(ligne.gene, np.nan)}
        for colonne in colonnes_env:
            resultat[f"{colonne}_j0"] = env_j0.get(colonne, np.nan)
            resultat[f"{colonne}_j1"] = env_j1.get(colonne, np.nan)
        for colonne in ("manque_sommeil", "activite"):
            resultat[f"{colonne}_j0"] = personnel[jour][colonne]
            # La veille n'existe que si ce jour-là a aussi été noté.
            resultat[f"{colonne}_j1"] = personnel.get(veille, {}).get(colonne, np.nan)
        lignes.append(resultat)

    tableau = pd.DataFrame(lignes)
    colonnes_numeriques = [c for c in tableau.columns if c != "date"]
    tableau[colonnes_numeriques] = tableau[colonnes_numeriques].apply(pd.to_numeric, errors="coerce")
    return tableau
