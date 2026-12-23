"""Récupération de la qualité de l'air et de la météo via Open-Meteo.

- API qualité de l'air : PM10, PM2.5, pollens, indice UV (données horaires).
- API météo : température et humidité (données horaires).
Toutes les requêtes utilisent timezone=auto : les heures sont celles du lieu,
donc les moyennes journalières suivent la journée locale.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pandas as pd
import requests

from ..lieu import arrondir

URL_AIR = "https://air-quality-api.open-meteo.com/v1/air-quality"
URL_METEO = "https://api.open-meteo.com/v1/forecast"
URL_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"

DELAI_SECONDES = 20
PAST_DAYS_MAX = 92  # limite du paramètre past_days d'Open-Meteo

POLLENS = [
    "alder_pollen", "birch_pollen", "grass_pollen",
    "mugwort_pollen", "olive_pollen", "ragweed_pollen",
]
VARIABLES_AIR = ["pm10", "pm2_5", "uv_index", *POLLENS]
VARIABLES_METEO = ["temperature_2m", "relative_humidity_2m"]


class CollecteErreur(Exception):
    """Erreur lors d'un appel à Open-Meteo.

    `cle` est le code du message (traduit à l'affichage), `detail` le texte technique.
    """

    def __init__(self, cle: str, detail="") -> None:
        self.cle = cle
        self.detail = str(detail)
        super().__init__(f"{cle} : {self.detail}" if self.detail else cle)

    def vers_dict(self) -> dict:
        """Forme enregistrable (codes seulement) pour le suivi de l'IA."""
        return {"cle": self.cle, "detail": self.detail}


# ---------------------------------------------------------------------------
# Outils internes
# ---------------------------------------------------------------------------

def _appeler(url: str, parametres: dict) -> dict:
    """Appel HTTP GET avec gestion des erreurs Open-Meteo."""
    try:
        reponse = requests.get(url, params=parametres, timeout=DELAI_SECONDES)
        donnees = reponse.json()
    except (requests.RequestException, ValueError) as erreur:
        raise CollecteErreur("erreur_appel", erreur) from erreur
    if reponse.status_code != 200 or donnees.get("error"):
        raise CollecteErreur("erreur_refus", donnees.get("reason", reponse.status_code))
    return donnees


def _horaire_vers_tableau(donnees: dict, variables: list[str]) -> pd.DataFrame:
    """Transforme la partie « hourly » d'une réponse en tableau, avec une colonne date locale."""
    horaire = donnees.get("hourly", {}) or {}
    tableau = pd.DataFrame({"time": horaire.get("time", [])})
    for variable in variables:
        valeurs = horaire.get(variable, [None] * len(tableau))
        tableau[variable] = pd.to_numeric(pd.Series(valeurs, dtype="object"), errors="coerce")
    # Les heures sont déjà locales (timezone=auto) : les 10 premiers caractères donnent le jour.
    tableau["date"] = tableau["time"].astype(str).str[:10]
    return tableau


def date_locale(donnees: dict) -> date:
    """Date du jour au lieu demandé, d'après le décalage horaire renvoyé par l'API."""
    decalage = int(donnees.get("utc_offset_seconds", 0) or 0)
    return (datetime.now(timezone.utc) + timedelta(seconds=decalage)).date()


def _parametres_periode(debut: date, fin: date) -> tuple[dict, bool]:
    """Choisit past_days (jours récents) ou start_date/end_date (jours anciens).

    Renvoie aussi un booléen : True si la période dépasse past_days (archive nécessaire).
    """
    aujourd_hui = date.today()
    # Marge d'un jour pour les écarts de fuseau horaire entre l'ordinateur et le lieu.
    jours_passes = (aujourd_hui - debut).days + 1
    if jours_passes <= PAST_DAYS_MAX:
        # forecast_days=2 : si l'ordinateur est déjà au lendemain du lieu (fuseaux différents),
        # ce jour existe quand même (en prévision, marqué provisoire).
        return {"past_days": max(jours_passes, 1), "forecast_days": 2}, False
    return {"start_date": debut.isoformat(), "end_date": fin.isoformat()}, True


# ---------------------------------------------------------------------------
# Récupération des données horaires
# ---------------------------------------------------------------------------

def recuperer_air(latitude: float, longitude: float, debut: date, fin: date) -> tuple[pd.DataFrame, dict]:
    """Qualité de l'air horaire (PM, pollens, UV) entre deux dates incluses."""
    periode, _ = _parametres_periode(debut, fin)
    parametres = {
        "latitude": arrondir(latitude), "longitude": arrondir(longitude),
        "hourly": ",".join(VARIABLES_AIR), "timezone": "auto", **periode,
    }
    donnees = _appeler(URL_AIR, parametres)
    return _horaire_vers_tableau(donnees, VARIABLES_AIR), donnees


def recuperer_meteo(latitude: float, longitude: float, debut: date, fin: date) -> tuple[pd.DataFrame, dict]:
    """Météo horaire (température, humidité) entre deux dates incluses."""
    periode, archive = _parametres_periode(debut, fin)
    parametres = {
        "latitude": arrondir(latitude), "longitude": arrondir(longitude),
        "hourly": ",".join(VARIABLES_METEO), "timezone": "auto", **periode,
    }
    donnees = _appeler(URL_ARCHIVE if archive else URL_METEO, parametres)
    return _horaire_vers_tableau(donnees, VARIABLES_METEO), donnees


def agreger_par_jour(air: pd.DataFrame, meteo: pd.DataFrame) -> pd.DataFrame:
    """Résumé journalier :
    PM2.5 et PM10 en moyenne sur 24 h (comme les valeurs guides de l'OMS),
    pollen = moyenne journalière de la somme des pollens,
    UV = maximum du jour, température minimale, moyenne et maximale, humidité moyenne.
    """
    air = air.copy()
    air["pollen_total"] = air[POLLENS].sum(axis=1, min_count=1)
    groupes_air = air.groupby("date")
    jours_air = pd.DataFrame({
        "pm25": groupes_air["pm2_5"].mean(),
        "pm10": groupes_air["pm10"].mean(),
        "pollen": groupes_air["pollen_total"].mean(),
        "uv": groupes_air["uv_index"].max(),
    })
    groupes_meteo = meteo.groupby("date")
    jours_meteo = pd.DataFrame({
        "temp_min": groupes_meteo["temperature_2m"].min(),
        "temp_moy": groupes_meteo["temperature_2m"].mean(),
        "temp_max": groupes_meteo["temperature_2m"].max(),
        "humidite": groupes_meteo["relative_humidity_2m"].mean(),
    })
    jours = jours_air.join(jours_meteo, how="outer")
    jours.index.name = "date"
    return jours.reset_index()


def environnement_journalier(latitude: float, longitude: float, debut: date, fin: date) -> pd.DataFrame:
    """Environnement journalier pour un lieu et une période.

    Colonnes : date, latitude, longitude, pm25, pm10, pollen, uv, temp_min, temp_moy, temp_max,
    humidite, provisoire (1 pour la journée en cours au lieu demandé).
    """
    air, brut_air = recuperer_air(latitude, longitude, debut, fin)
    meteo, _ = recuperer_meteo(latitude, longitude, debut, fin)
    jours = agreger_par_jour(air, meteo)
    jours = jours[(jours["date"] >= debut.isoformat()) & (jours["date"] <= fin.isoformat())].copy()
    aujourd_hui_local = date_locale(brut_air).isoformat()
    jours["provisoire"] = (jours["date"] >= aujourd_hui_local).astype(int)
    jours["latitude"] = arrondir(latitude)
    jours["longitude"] = arrondir(longitude)
    return jours


def niveaux_du_jour(latitude: float, longitude: float) -> tuple[str, dict]:
    """Niveaux de la journée en cours au lieu donné (date locale, valeurs)."""
    aujourd_hui = date.today()
    jours = environnement_journalier(latitude, longitude, aujourd_hui - timedelta(days=1),
                                     aujourd_hui + timedelta(days=1))
    if jours.empty:
        raise CollecteErreur("erreur_aucune_donnee")
    # La journée provisoire la plus ancienne est « aujourd'hui » au lieu demandé.
    en_cours = jours[jours["provisoire"] == 1]
    ligne = (en_cours.iloc[0] if not en_cours.empty else jours.iloc[-1])
    return str(ligne["date"]), ligne.to_dict()


def verifier_disponibilite(latitude: float, longitude: float) -> dict[str, bool]:
    """Vérifie quelles variables existent pour ce lieu (ex. : pollen, absent hors d'Europe)."""
    aujourd_hui = date.today()
    air, _ = recuperer_air(latitude, longitude, aujourd_hui - timedelta(days=3), aujourd_hui)
    meteo, _ = recuperer_meteo(latitude, longitude, aujourd_hui - timedelta(days=3), aujourd_hui)
    return {
        "pm25": bool(air["pm2_5"].notna().any()),
        "pm10": bool(air["pm10"].notna().any()),
        "pollen": bool(air[POLLENS].notna().any().any()),
        "uv": bool(air["uv_index"].notna().any()),
        "temperature": bool(meteo["temperature_2m"].notna().any()),
        "humidite": bool(meteo["relative_humidity_2m"].notna().any()),
    }
