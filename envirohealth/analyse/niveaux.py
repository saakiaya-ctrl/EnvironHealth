"""Comparaison des niveaux du jour aux seuils de l'OMS ou aux repères."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .. import config
from ..langues import nombre, nombre_court, t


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
        return t("situation_indisponible")
    if depasse_haut(valeur, seuil):
        return t("situation_au_dessus")
    if seuil.bas is not None and valeur < seuil.bas:
        return t("situation_en_dessous")
    return t("situation_norme")


def _reference(seuil: config.Seuil) -> str:
    morceaux = []
    if seuil.bas is not None:
        morceaux.append(f"≥ {nombre_court(seuil.bas)}")
    if seuil.haut is not None:
        morceaux.append(f"{'<' if seuil.haut_inclus else '≤'} {nombre_court(seuil.haut)}")
    return f" {t('et')} ".join(morceaux) + (f" {seuil.unite}" if seuil.unite else "")


def evaluer_niveaux(valeurs: dict, soupcons: list[str], disponibilite: dict | None = None) -> list[dict]:
    """Une ligne par variable : valeur du jour, seuil de référence, source et situation."""
    disponibilite = disponibilite or {}
    lignes = []
    for colonne, seuil in config.SEUILS.items():
        valeur = _nombre(valeurs.get(colonne))
        if colonne == "pollen" and disponibilite.get("pollen") is False:
            valeur = None
        lignes.append({
            t("niveaux_col_facteur"): seuil.libelle,
            t("niveaux_col_soupcon"): "⭐" if config.COLONNE_VERS_SOUPCON.get(colonne) in soupcons else "",
            t("niveaux_col_niveau"): "—" if valeur is None else f"{nombre(valeur, 1)} {seuil.unite}".strip(),
            t("niveaux_col_reference"): _reference(seuil),
            t("niveaux_col_source"): seuil.libelle_source,
            t("niveaux_col_situation"): _situation(valeur, seuil),
            t("niveaux_col_note"): seuil.note,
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
    for borne, code in config.ECHELLE_UV:
        if uv >= borne:
            return t(f"uv_{code}")
    return t("uv_faible")


def _case_particules(nom: str, colonne: str, valeur: float | None) -> Case:
    seuil = config.SEUILS[colonne]
    if valeur is None:
        return Case(nom, "—", t("case_manquante"), "normal")
    texte = f"{nombre(valeur, 0)} µg/m³"
    if depasse_haut(valeur, seuil):
        return Case(nom, texte, t("case_au_dessus_oms", seuil=nombre_court(seuil.haut)), "alerte")
    return Case(nom, texte, t("case_sous_oms", seuil=nombre_court(seuil.haut)), "normal")


def _case_temperature(temp_min: float | None, temp_max: float | None) -> Case:
    seuil = config.SEUILS["temp_min"]
    nom = t("case_temperature")
    if temp_min is None:
        return Case(nom, "—", t("case_manquante"), "normal")
    maximum = "—" if temp_max is None else f"{nombre(temp_max, 0)} °C"
    texte = f"{nombre(temp_min, 0)} °C / {maximum}"
    if temp_min < seuil.bas:
        return Case(nom, texte, t("case_air_froid", seuil=nombre_court(seuil.bas)), "alerte")
    return Case(nom, texte, t("case_pas_air_froid", seuil=nombre_court(seuil.bas)), "normal")


def _case_humidite(humidite: float | None) -> Case:
    seuil = config.SEUILS["humidite"]
    nom = t("case_humidite")
    if humidite is None:
        return Case(nom, "—", t("case_manquante"), "normal")
    texte = f"{nombre(humidite, 0)} %"
    if humidite > seuil.haut:
        return Case(nom, texte, t("case_air_humide", seuil=nombre_court(seuil.haut)), "alerte")
    if humidite < seuil.bas:
        return Case(nom, texte, t("case_air_sec", seuil=nombre_court(seuil.bas)), "alerte")
    return Case(nom, texte, t("case_confortable", bas=nombre_court(seuil.bas),
                             haut=nombre_court(seuil.haut)), "normal")


def _case_uv(uv: float | None) -> Case:
    seuil = config.SEUILS["uv"]
    nom = t("case_uv")
    if uv is None:
        return Case(nom, "—", t("case_manquante"), "normal")
    etat = "alerte" if depasse_haut(uv, seuil) else "normal"
    return Case(nom, nombre(uv, 0), t("case_uv_echelle", niveau=niveau_uv(uv)), etat)


def _case_pollen(pollen: float | None, disponible: bool) -> Case:
    seuil = config.SEUILS["pollen"]
    nom = t("case_pollen")
    if not disponible:
        return Case(nom, "—", t("case_indisponible"), "indisponible")
    if pollen is None:
        return Case(nom, "—", t("case_manquante"), "normal")
    texte = f"{nombre(pollen, 0)} grains/m³"
    if depasse_haut(pollen, seuil):
        return Case(nom, texte, t("case_au_dessus_repere", seuil=nombre_court(seuil.haut)), "alerte")
    return Case(nom, texte, t("case_sous_repere", seuil=nombre_court(seuil.haut)), "normal")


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
