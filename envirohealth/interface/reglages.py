"""Onglet « Réglages » : changer de lieu, voir les soupçons, effacer ses données."""

from __future__ import annotations

import streamlit as st

from .. import config
from .composants import (
    appliquer_lieu, choix_soupcons, facteur_disponible, resume_disponibilite, selecteur_lieu,
)
from .style import carte


def afficher(base, est_demo: bool, mode_app: str, trace) -> None:
    if est_demo:
        with carte("reglages_demo"):
            st.markdown("## Réglages")
            st.write("Mode démo : les réglages concernent vos données personnelles. "
                     "Choisissez « Mes données » en haut à droite pour les modifier.")
        return

    # --- Lieu -------------------------------------------------------------
    with carte("reglages_lieu"):
        lieu = base.lieu_actuel()
        disponibilite = base.lire_profil("disponibilite", {})
        st.markdown("## Lieu")
        if lieu:
            st.write(f"Lieu actuel : **{lieu.libelle}** ({lieu.latitude}, {lieu.longitude})")
            st.caption(resume_disponibilite(disponibilite))
        st.caption("Le lieu est enregistré avec chaque note : changer de lieu ne modifie pas les jours déjà notés.")
        with st.expander("Changer de lieu"):
            choisi = selecteur_lieu("reglages")
            if choisi and appliquer_lieu(base, choisi, trace):
                st.rerun()

    # --- Soupçons ---------------------------------------------------------
    with carte("reglages_soupcons"):
        st.markdown("## Soupçons")
        soupcons = base.lire_profil("soupcons", [])
        if base.nombre_notes() == 0:
            options = [c for c in config.SOUPCONS_POSSIBLES if facteur_disponible(c, disponibilite)]
            nouveaux = choix_soupcons(options, [s for s in soupcons if s in options], "reglages_soupcons")
            if st.button("Enregistrer les soupçons", disabled=nouveaux is None):
                base.ecrire_profil("soupcons", nouveaux)
                trace.noter("Réglages", "Soupçons modifiés", {"soupcons": nouveaux})
                st.rerun()
        else:
            st.write(", ".join(config.FACTEURS[s].libelle for s in soupcons) or "Aucun")
            st.caption("Les soupçons sont fixés après la première note : les choisir après avoir vu "
                       "les données fausserait l'analyse.")

    # --- Effacement -------------------------------------------------------
    with carte("reglages_donnees"):
        st.markdown("## Mes données")
        if mode_app == "cloud":
            st.caption("Version en ligne : vos données ne vivent que dans cette session.")
        confirmer = st.checkbox("Je veux effacer toutes mes données (journal, lieu, soupçons, suivi)")
        if st.button("Effacer mes données", disabled=not confirmer):
            base.tout_effacer()
            st.rerun()
