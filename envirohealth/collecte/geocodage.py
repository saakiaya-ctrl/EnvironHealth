"""Recherche d'un lieu par son nom (API de géocodage Open-Meteo)."""

from __future__ import annotations

import requests

from ..lieu import Lieu
from .open_meteo import DELAI_SECONDES, CollecteErreur

URL_GEOCODAGE = "https://geocoding-api.open-meteo.com/v1/search"


def rechercher_lieux(nom: str, nombre: int = 8, langue: str = "fr") -> list[Lieu]:
    """Renvoie plusieurs lieux correspondant au nom saisi (nom, région, pays).

    `langue` ("fr" ou "en") est transmise à l'API : les noms de villes, de régions et
    de pays sont renvoyés dans cette langue.
    """
    nom = (nom or "").strip()
    if len(nom) < 2:
        return []
    try:
        reponse = requests.get(
            URL_GEOCODAGE,
            params={"name": nom, "count": nombre, "language": langue, "format": "json"},
            timeout=DELAI_SECONDES,
        )
        reponse.raise_for_status()
        donnees = reponse.json()
    except (requests.RequestException, ValueError) as erreur:
        raise CollecteErreur("erreur_geocodage", erreur) from erreur

    lieux = []
    for resultat in donnees.get("results", []) or []:
        lieux.append(
            Lieu(
                nom=resultat.get("name", ""),
                region=resultat.get("admin1", "") or "",
                pays=resultat.get("country", "") or "",
                latitude=resultat["latitude"],
                longitude=resultat["longitude"],
            )
        )
    return lieux


def lieu_depuis_position(latitude: float, longitude: float) -> Lieu:
    """Crée un lieu à partir de la géolocalisation du navigateur.

    Open-Meteo ne propose pas de géocodage inverse : le lieu est nommé « Ma position »
    (code traduit à l'affichage).
    """
    return Lieu(nom="@lieu_ma_position", region="", pays="", latitude=latitude, longitude=longitude)
