"""Onglet « Réglages » : changer de lieu, voir les soupçons, effacer ses données."""

from __future__ import annotations

import streamlit as st

from .. import config
from ..langues import langue_courante, nombre_court, t
from .composants import (
    appliquer_lieu, choix_soupcons, facteur_disponible, resume_disponibilite, selecteur_lieu,
)
from .style import carte


def afficher(base, est_demo: bool, mode_app: str, trace) -> None:
    if est_demo:
        with carte("reglages_demo"):
            st.markdown(f"## {t('reglages_titre')}")
            st.write(t("reglages_demo"))
        return

    # --- Lieu -------------------------------------------------------------
    with carte("reglages_lieu"):
        lieu = base.lieu_actuel()
        disponibilite = base.lire_profil("disponibilite", {})
        st.markdown(f"## {t('reglages_lieu')}")
        if lieu:
            st.write(t("reglages_lieu_actuel", lieu=lieu.libelle, latitude=nombre_court(lieu.latitude),
                       longitude=nombre_court(lieu.longitude)))
            st.caption(resume_disponibilite(disponibilite))
        st.caption(t("reglages_lieu_aide"))
        with st.expander(t("reglages_changer_lieu")):
            choisi = selecteur_lieu("reglages")
            if choisi and appliquer_lieu(base, choisi, trace):
                st.rerun()

    # --- Soupçons ---------------------------------------------------------
    with carte("reglages_soupcons"):
        st.markdown(f"## {t('reglages_soupcons')}")
        soupcons = base.lire_profil("soupcons", [])
        if base.nombre_notes() == 0:
            options = [c for c in config.SOUPCONS_POSSIBLES if facteur_disponible(c, disponibilite)]
            nouveaux = choix_soupcons(options, [s for s in soupcons if s in options], "reglages_soupcons")
            if st.button(t("reglages_enregistrer_soupcons"), disabled=nouveaux is None):
                base.ecrire_profil("soupcons", nouveaux)
                trace.noter("reglages", "trace_soupcons_modifies", {"soupcons": nouveaux})
                st.rerun()
        else:
            st.write(", ".join(config.FACTEURS[s].libelle for s in soupcons) or t("aucun"))
            st.caption(t("reglages_soupcons_fixes"))

    # --- Effacement -------------------------------------------------------
    with carte("reglages_donnees"):
        st.markdown(f"## {t('reglages_mes_donnees')}")
        if mode_app == "cloud":
            st.caption(t("reglages_cloud"))
        confirmer = st.checkbox(t("reglages_confirmer"))
        if st.button(t("reglages_effacer"), disabled=not confirmer):
            base.tout_effacer()
            base.ecrire_profil("langue", langue_courante())   # la langue choisie n'est pas une donnée de santé
            st.rerun()
