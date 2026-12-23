"""Synchronisation : récupère l'environnement manquant pour chaque jour noté et sa veille.

Chaque jour est récupéré au lieu où la personne était ce jour-là. Les journées
« provisoires » (récupérées avant la fin de la journée) sont récupérées à nouveau.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from ..analyse.preparation import besoins_environnement
from ..analyse.trace import trace_ou_muette
from .open_meteo import CollecteErreur, environnement_journalier


def journees_manquantes(base) -> set[tuple[str, float, float]]:
    """Journées (date, lat, lon) nécessaires mais absentes, ou provisoires d'un jour passé.

    Une journée provisoire récente n'est pas redemandée : elle ne peut pas encore
    être complète. On tolère un jour d'écart, car l'ordinateur et le lieu peuvent
    ne pas avoir la même date (fuseaux horaires).
    """
    besoins = besoins_environnement(base.lire_journal())
    limite = (date.today() - timedelta(days=1)).isoformat()
    en_cours = {cle for cle in base.cles_environnement(provisoire=True) if cle[0] >= limite}
    return besoins - base.cles_environnement_definitives() - en_cours


def synchroniser(base, trace=None) -> dict:
    """Récupère les journées manquantes, groupées par lieu. Renvoie un résumé
    (les erreurs sont des CollecteErreur, traduites à l'affichage)."""
    trace = trace_ou_muette(trace)
    manquantes = journees_manquantes(base)
    resume = {"demandees": len(manquantes), "recues": 0, "erreurs": []}
    if not manquantes:
        return resume

    par_lieu: dict[tuple[float, float], list[str]] = defaultdict(list)
    for jour, latitude, longitude in manquantes:
        par_lieu[(latitude, longitude)].append(jour)

    for (latitude, longitude), jours in par_lieu.items():
        debut, fin = date.fromisoformat(min(jours)), date.fromisoformat(max(jours))
        trace.noter("collecte", "trace_appel_open_meteo",
                    {"latitude": latitude, "longitude": longitude,
                     "du": debut.isoformat(), "au": fin.isoformat(), "jours_utiles": len(jours)})
        try:
            journees = environnement_journalier(latitude, longitude, debut, fin)
        except CollecteErreur as erreur:
            resume["erreurs"].append(erreur)
            trace.noter("collecte", "trace_echec_recuperation", {"erreur": erreur.vers_dict()})
            continue
        # On ne garde que les journées utiles (la période peut en contenir d'autres).
        journees = journees[journees["date"].isin(jours)]
        base.enregistrer_environnement(journees)
        resume["recues"] += len(journees)
        colonnes = ["pm25", "pm10", "pollen", "temp_min", "humidite", "uv"]
        trace.noter("collecte", "trace_env_recu", {
            "nombre": len(journees),
            "valeurs_manquantes": {c: int(journees[c].isna().sum()) for c in colonnes},
            "provisoires": int(journees["provisoire"].sum()),
        })
    return resume
