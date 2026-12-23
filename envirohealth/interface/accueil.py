"""Premier lancement : choix du lieu puis de 3 soupçons au maximum."""

from __future__ import annotations

from html import escape

import streamlit as st

from .. import config
from ..langues import t
from .composants import (
    afficher_messages_differes, appliquer_lieu, choix_soupcons, facteur_disponible,
    resume_disponibilite, selecteur_lieu,
)
from .style import carte, html


def afficher(base, trace) -> None:
    afficher_messages_differes()
    with carte("accueil_intro"):
        st.markdown(f"## {t('bienvenue')}")
        html(f'<p class="eh-muet">{escape(t("accueil_intro"))}</p>')

    # Étape 1 : le lieu.
    lieu = base.lieu_actuel()
    with carte("accueil_lieu"):
        st.markdown(f"### {t('accueil_etape_ville')}")
        if lieu is None:
            choisi = selecteur_lieu("accueil")
            if choisi and appliquer_lieu(base, choisi, trace):
                st.rerun()
            return
        disponibilite = base.lire_profil("disponibilite", {})
        st.success(t("accueil_lieu", lieu=lieu.libelle))
        st.caption(resume_disponibilite(disponibilite))
        with st.expander(t("accueil_autre_lieu")):
            choisi = selecteur_lieu("accueil_changer")
            if choisi and appliquer_lieu(base, choisi, trace):
                st.rerun()

    # Étape 2 : les soupçons.
    with carte("accueil_soupcons"):
        st.markdown(f"### {t('accueil_etape_soupcons')}")
        options = [c for c in config.SOUPCONS_POSSIBLES if facteur_disponible(c, disponibilite)]
        exclus = [c for c in config.SOUPCONS_POSSIBLES if c not in options]
        if exclus:
            st.info(t("accueil_exclus", noms=", ".join(config.FACTEURS[c].libelle for c in exclus)))
        soupcons = choix_soupcons(options, [], "accueil_soupcons")
        st.caption(t("accueil_soupcons_aide"))

        if st.button(t("accueil_commencer"), type="primary", disabled=soupcons is None):
            base.ecrire_profil("soupcons", soupcons)
            base.ecrire_profil("configuration_terminee", True)
            trace.noter("reglages", "trace_premier_lancement",
                        {"soupcons": soupcons, "lieu": lieu.vers_dict()})
            st.rerun()
