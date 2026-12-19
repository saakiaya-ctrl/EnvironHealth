"""État de la session : choix du mode (données personnelles ou démo) et base active.

- Mode "local" : base SQLite sur le disque, partagée par les sessions de l'ordinateur.
- Mode "cloud" : une base en mémoire PAR SESSION (st.session_state) ; rien n'est
  conservé après la fermeture de l'onglet et aucune session ne voit les données d'une autre.
- Mode "demo"  : seul le mode démo est proposé.
La démo utilise toujours sa propre base en mémoire : elle ne touche jamais aux vraies données.

Il n'y a pas de barre latérale : le choix « Mes données / Mode démo » est en haut à droite,
le lieu est affiché sous le titre.
"""

from __future__ import annotations

import streamlit as st

from .. import config
from ..analyse.trace import Trace
from ..demo import generer_demo
from ..stockage import Base
from .style import entete

SCENARIOS_COURTS = {"declencheur": "Déclencheur trouvé", "aucun_lien": "Aucun lien"}


def _base_personnelle(mode_app: str) -> Base:
    if "base_perso" not in st.session_state:
        chemin = ":memory:" if mode_app == "cloud" else config.CHEMIN_BASE
        st.session_state["base_perso"] = Base(chemin)
    return st.session_state["base_perso"]


def _base_demo(scenario: str) -> Base:
    if "base_demo" not in st.session_state:
        st.session_state["base_demo"] = Base(":memory:")
    base = st.session_state["base_demo"]
    if st.session_state.get("scenario_genere") != scenario:
        generer_demo(base, scenario)
        st.session_state["scenario_genere"] = scenario
    return base


def barre_superieure(mode_app: str) -> tuple[Base, bool]:
    """En-tête (titre + lieu) à gauche, choix des données à droite. Renvoie (base, est_demo)."""
    gauche, droite = st.columns([3, 2], vertical_alignment="center")

    with droite, st.container(horizontal_alignment="right"):
        if mode_app == "demo":
            est_demo = True
        else:
            choix = st.segmented_control(
                "Données", ["Mes données", "Mode démo"], default="Mes données", required=True,
                key="choix_donnees", label_visibility="collapsed",
            )
            est_demo = choix == "Mode démo"
        if est_demo:
            scenario = st.segmented_control(
                "Scénario de démonstration", list(SCENARIOS_COURTS), format_func=SCENARIOS_COURTS.get,
                default="declencheur", required=True, key="scenario_demo", label_visibility="collapsed",
            )
            base = _base_demo(scenario)
        else:
            base = _base_personnelle(mode_app)

    with gauche:
        lieu = base.lieu_actuel()
        entete(lieu.libelle if lieu else None)

    if est_demo:
        st.caption("Mode démo : 30 jours fictifs, générés sans appel à l'API. "
                   "Vos vraies données ne sont pas modifiées.")
    elif mode_app == "cloud":
        st.warning("Version en ligne : vos notes restent dans cette session et seront perdues à sa fermeture.")
    return base, est_demo


def trace_pour(base: Base) -> Trace:
    return Trace(base)
