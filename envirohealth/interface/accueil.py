"""Premier lancement : choix du lieu puis de 3 soupçons au maximum."""

from __future__ import annotations

import streamlit as st

from .. import config
from .composants import (
    afficher_messages_differes, appliquer_lieu, choix_soupcons, facteur_disponible,
    resume_disponibilite, selecteur_lieu,
)
from .style import carte, html


def afficher(base, trace) -> None:
    afficher_messages_differes()
    with carte("accueil_intro"):
        st.markdown("## Bienvenue")
        html('<p class="eh-muet">Chaque soir, vous notez votre gêne respiratoire, votre sommeil et votre '
             "activité. L'application ajoute la pollution, le pollen et la météo de votre ville, puis "
             "cherche, au fil des semaines, ce qui semble déclencher vos crises.</p>")

    # Étape 1 : le lieu.
    lieu = base.lieu_actuel()
    with carte("accueil_lieu"):
        st.markdown("### 1. Votre ville")
        if lieu is None:
            choisi = selecteur_lieu("accueil")
            if choisi and appliquer_lieu(base, choisi, trace):
                st.rerun()
            return
        disponibilite = base.lire_profil("disponibilite", {})
        st.success(f"Lieu : {lieu.libelle}")
        st.caption(resume_disponibilite(disponibilite))
        with st.expander("Choisir un autre lieu"):
            choisi = selecteur_lieu("accueil_changer")
            if choisi and appliquer_lieu(base, choisi, trace):
                st.rerun()

    # Étape 2 : les soupçons.
    with carte("accueil_soupcons"):
        st.markdown("### 2. Vos soupçons")
        options = [c for c in config.SOUPCONS_POSSIBLES if facteur_disponible(c, disponibilite)]
        exclus = [c for c in config.SOUPCONS_POSSIBLES if c not in options]
        if exclus:
            st.info(", ".join(config.FACTEURS[c].libelle for c in exclus)
                    + " : donnée indisponible pour ce lieu, ne peut pas être choisi.")
        soupcons = choix_soupcons(options, [], "accueil_soupcons")
        st.caption("Vos soupçons seront testés en premier. Les autres facteurs seront aussi "
                   "examinés après 30 notes. Les soupçons sont fixés dès la première note, "
                   "pour que l'analyse reste honnête.")

        if st.button("Commencer", type="primary", disabled=soupcons is None):
            base.ecrire_profil("soupcons", soupcons)
            base.ecrire_profil("configuration_terminee", True)
            trace.noter("Réglages", "Premier lancement terminé",
                        {"soupcons": [config.FACTEURS[s].libelle for s in soupcons], "lieu": lieu.libelle})
            st.rerun()
