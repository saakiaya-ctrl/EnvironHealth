"""Outils statistiques : corrélation de Spearman et correction de Holm."""

from __future__ import annotations

import math
import warnings

import numpy as np
from scipy import stats


def spearman(x, y) -> tuple[float, float, int]:
    """Corrélation de Spearman entre deux séries, en ignorant les paires incomplètes.

    Renvoie (rho, p, n). Si le calcul est impossible (trop peu de paires ou
    une série constante), rho vaut NaN et p vaut 1.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    garder = ~(np.isnan(x) | np.isnan(y))
    x, y = x[garder], y[garder]
    n = int(len(x))
    if n < 3 or np.all(x == x[0]) or np.all(y == y[0]):
        return math.nan, 1.0, n
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        resultat = stats.spearmanr(x, y)
    rho, p = float(resultat.statistic), float(resultat.pvalue)
    if math.isnan(rho):
        return math.nan, 1.0, n
    return rho, p, n


def holm(p_valeurs: list[float]) -> list[float]:
    """Correction de Holm-Bonferroni (procédure descendante).

    Les p-valeurs sont triées ; la i-ème plus petite (i = 0, 1, ...) est multipliée
    par (m - i). On impose ensuite que les valeurs corrigées ne décroissent pas,
    et on plafonne à 1. Les p-valeurs corrigées sont rendues dans l'ordre d'origine.
    """
    m = len(p_valeurs)
    if m == 0:
        return []
    ordre = sorted(range(m), key=lambda i: p_valeurs[i])
    corrigees = [0.0] * m
    maximum_courant = 0.0
    for rang, indice in enumerate(ordre):
        valeur = min(1.0, (m - rang) * p_valeurs[indice])
        maximum_courant = max(maximum_courant, valeur)
        corrigees[indice] = maximum_courant
    return corrigees
