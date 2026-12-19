"""Comparaison des niveaux du jour aux seuils de l'OMS ou aux repères."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .. import config


def _nombre(valeur) -> float | None:
    """Convertit en float ; None pour une valeur absente ou NaN."""
    if valeur is None:
        return None
    try:
        valeur = float(valeur)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(valeur) else valeur


def depasse_haut(valeur: float, seuil: config.Seuil) -> bool:
    if seuil.haut is None:
        return False
    return valeur >= seuil.haut if seuil.haut_inclus else valeur > seuil.haut


def _situation(valeur: float | None, seuil: config.Seuil) -> str:
    if valeur is None:
        return "Donnée indisponible"
    if depasse_haut(valeur, seuil):
        return "Au-dessus du seuil"
    if seuil.bas is not None and valeur < seuil.bas:
        return "En dessous du seuil"
    return "Dans la norme"


def _reference(seuil: config.Seuil) -> str:
    morceaux = []
    if seuil.bas is not None:
        morceaux.append(f"≥ {seuil.bas:g}")
    if seuil.haut is not None:
        morceaux.append(f"{'<' if seuil.haut_inclus else '≤'} {seuil.haut:g}")
    return " et ".join(morceaux) + (f" {seuil.unite}" if seuil.unite else "")


def evaluer_niveaux(valeurs: dict, soupcons: list[str], disponibilite: dict | None = None) -> list[dict]:
    """Une ligne par variable : valeur du jour, seuil de référence, source et situation."""
    disponibilite = disponibilite or {}
    lignes = []
    for colonne, seuil in config.SEUILS.items():
        valeur = _nombre(valeurs.get(colonne))
        if colonne == "pollen" and disponibilite.get("pollen") is False:
            valeur = None
        lignes.append({
            "Facteur": seuil.libelle,
            "Votre soupçon": "⭐" if config.COLONNE_VERS_SOUPCON.get(colonne) in soupcons else "",
            "Niveau du jour": "—" if valeur is None else f"{valeur:.1f} {seuil.unite}".strip(),
            "Référence": _reference(seuil),
            "Source": seuil.source,
            "Situation": _situation(valeur, seuil),
            "Note": seuil.note,
        })
    return lignes


# ---------------------------------------------------------------------------
# Cases de l'encadré « L'air aujourd'hui »
# ---------------------------------------------------------------------------


@dataclass
class Case:
    """Une case : nom, valeur affichée, statut et état ("normal", "alerte" ou "indisponible")."""

    nom: str
    valeur: str
    statut: str
    etat: str


def niveau_uv(uv: float) -> str:
    """Libellé de l'échelle OMS de l'indice UV."""
    for borne, libelle in config.ECHELLE_UV:
        if uv >= borne:
            return libelle
    return "Faible"


def _case_particules(nom: str, colonne: str, valeur: float | None) -> Case:
    seuil = config.SEUILS[colonne]
    if valeur is None:
        return Case(nom, "—", "Donnée manquante", "normal")
    if depasse_haut(valeur, seuil):
        return Case(nom, f"{valeur:.0f} µg/m³", f"Au-dessus du seuil OMS ({seuil.haut:g})", "alerte")
    return Case(nom, f"{valeur:.0f} µg/m³", f"Sous le seuil OMS ({seuil.haut:g})", "normal")


def _case_temperature(temp_min: float | None, temp_max: float | None) -> Case:
    seuil = config.SEUILS["temp_min"]
    if temp_min is None:
        return Case("Température", "—", "Donnée manquante", "normal")
    maximum = "—" if temp_max is None else f"{temp_max:.0f} °C"
    texte = f"{temp_min:.0f} °C / {maximum}"
    if temp_min < seuil.bas:
        return Case("Température", texte, f"Air froid (min. < {seuil.bas:g} °C)", "alerte")
    return Case("Température", texte, f"Pas d'air froid (min. ≥ {seuil.bas:g} °C)", "normal")


def _case_humidite(humidite: float | None) -> Case:
    seuil = config.SEUILS["humidite"]
    if humidite is None:
        return Case("Humidité", "—", "Donnée manquante", "normal")
    texte = f"{humidite:.0f} %"
    if humidite > seuil.haut:
        return Case("Humidité", texte, f"Air humide (> {seuil.haut:g} %)", "alerte")
    if humidite < seuil.bas:
        return Case("Humidité", texte, f"Air sec (< {seuil.bas:g} %)", "alerte")
    return Case("Humidité", texte, f"Zone confortable ({seuil.bas:g}-{seuil.haut:g} %)", "normal")


def _case_uv(uv: float | None) -> Case:
    seuil = config.SEUILS["uv"]
    if uv is None:
        return Case("Indice UV", "—", "Donnée manquante", "normal")
    libelle = niveau_uv(uv)
    etat = "alerte" if depasse_haut(uv, seuil) else "normal"
    return Case("Indice UV", f"{uv:.0f}", f"{libelle} (échelle OMS)", etat)


def _case_pollen(pollen: float | None, disponible: bool) -> Case:
    seuil = config.SEUILS["pollen"]
    if not disponible:
        return Case("Pollen", "—", "Indisponible ici", "indisponible")
    if pollen is None:
        return Case("Pollen", "—", "Donnée manquante", "normal")
    texte = f"{pollen:.0f} grains/m³"
    if depasse_haut(pollen, seuil):
        return Case("Pollen", texte, f"Au-dessus du repère ({seuil.haut:g})", "alerte")
    return Case("Pollen", texte, f"Sous le repère ({seuil.haut:g})", "normal")


def cases_air(valeurs: dict, disponibilite: dict | None = None) -> list[Case]:
    """Les six cases de l'encadré, dans l'ordre d'affichage (grille de 2 colonnes)."""
    disponibilite = disponibilite or {}
    v = {cle: _nombre(valeurs.get(cle)) for cle in
         ("pm10", "pm25", "temp_min", "temp_max", "humidite", "uv", "pollen")}
    return [
        _case_particules("PM10", "pm10", v["pm10"]),
        _case_particules("PM2.5", "pm25", v["pm25"]),
        _case_temperature(v["temp_min"], v["temp_max"]),
        _case_humidite(v["humidite"]),
        _case_uv(v["uv"]),
        _case_pollen(v["pollen"], disponibilite.get("pollen", True) is not False),
    ]
