"""État de la session : choix du mode (données personnelles ou démo) et base active.

- Mode "local" : base SQLite sur le disque, partagée par les sessions de l'ordinateur.
- Mode "cloud" : une base en mémoire PAR SESSION (st.session_state) ; rien n'est
  conservé après la fermeture de l'onglet et aucune session ne voit les données d'une autre.
- Mode "demo"  : seul le mode démo est proposé.
La démo utilise toujours sa propre base en mémoire : elle ne touche jamais aux vraies données.

Il n'y a pas de barre latérale : le choix de la langue (FR | EN) et le choix
« Mes données / Mode démo » sont en haut à droite, le lieu est affiché sous le titre.
"""

from __future__ import annotations

import streamlit as st

from .. import config
from ..analyse.trace import Trace
from ..demo import SCENARIOS, generer_demo
from ..langues import CLE_SESSION, LANGUE_PAR_DEFAUT, LANGUES, t
from ..stockage import Base
from .style import entete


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


# ---------------------------------------------------------------------------
# Langue : gardée dans st.session_state et dans le profil (retrouvée au prochain lancement)
# ---------------------------------------------------------------------------

# Langue des profils créés quand l'application n'existait qu'en français.
LANGUE_ANCIENS_PROFILS = "fr"


def langue_du_profil(base: Base) -> str:
    """Langue à utiliser pour ce profil.

    - langue enregistrée (choisie avec le sélecteur) : elle est gardée ;
    - profil déjà configuré sans langue enregistrée : il date de la version française,
      la personne garde donc le français ;
    - nouvel utilisateur : langue par défaut (anglais).
    """
    langue = base.lire_profil("langue")
    if langue in LANGUES:
        return langue
    if base.lire_profil("configuration_terminee", False):
        return LANGUE_ANCIENS_PROFILS
    return LANGUE_PAR_DEFAUT


def _initialiser_langue(mode_app: str) -> None:
    """Au début de la session, reprend la langue du profil (anglais pour un nouvel utilisateur)."""
    if CLE_SESSION in st.session_state:
        return
    langue = LANGUE_PAR_DEFAUT   # mode vitrine (démo seule) : aucune base personnelle n'est ouverte
    if mode_app != "demo":
        langue = langue_du_profil(_base_personnelle(mode_app))
    st.session_state[CLE_SESSION] = langue


def _enregistrer_langue(mode_app: str) -> None:
    """Rappel du sélecteur : la nouvelle langue est enregistrée dans le profil."""
    if mode_app != "demo":
        _base_personnelle(mode_app).ecrire_profil("langue", st.session_state[CLE_SESSION])


def barre_superieure(mode_app: str) -> tuple[Base, bool]:
    """En-tête (titre + lieu) à gauche ; langue et choix des données à droite. Renvoie (base, est_demo)."""
    _initialiser_langue(mode_app)
    gauche, droite = st.columns([3, 2], vertical_alignment="center")

    with droite:
        # Sélecteur de langue sur sa propre ligne, visible à tout moment (premier lancement compris),
        # à la même place dans les deux langues ; le changement s'applique immédiatement.
        with st.container(horizontal=True, horizontal_alignment="right"):
            st.segmented_control(
                t("langue"), list(LANGUES), format_func=LANGUES.get, required=True,
                key=CLE_SESSION, label_visibility="collapsed",
                on_change=_enregistrer_langue, args=(mode_app,),
            )
        with st.container(horizontal=True, horizontal_alignment="right"):
            if mode_app == "demo":
                est_demo = True
            else:
                choix = st.segmented_control(
                    t("donnees"), ["perso", "demo"], format_func=lambda c: t(f"donnees_{c}"),
                    default="perso", required=True, key="choix_donnees", label_visibility="collapsed",
                )
                est_demo = choix == "demo"
        if est_demo:
            with st.container(horizontal_alignment="right"):
                scenario = st.segmented_control(
                    t("scenario_choix"), list(SCENARIOS), format_func=lambda c: t(f"scenario_court_{c}"),
                    default="declencheur", required=True, key="scenario_demo", label_visibility="collapsed",
                )
            base = _base_demo(scenario)
        else:
            base = _base_personnelle(mode_app)

    with gauche:
        lieu = base.lieu_actuel()
        entete(lieu.libelle if lieu else None)

    if est_demo:
        st.caption(t("demo_bandeau"))
    elif mode_app == "cloud":
        st.warning(t("cloud_bandeau"))
    return base, est_demo


def trace_pour(base: Base) -> Trace:
    return Trace(base)
