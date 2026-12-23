"""Onglet « Mes conseils » : uniquement à partir des liens retenus."""

from __future__ import annotations

import streamlit as st

from .. import config
from ..analyse.conseils import generer_conseils
from ..analyse.phases import Rapport
from ..langues import t
from .style import carte


def _a_savoir() -> None:
    with carte("a_savoir"):
        st.markdown(f"### {t('conseils_a_savoir')}")
        st.write(t("avertissement_medical"))


def afficher(rapport: Rapport) -> None:
    if rapport.phase != "analyse":
        with carte("conseils_vide"):
            st.markdown(f"## {t('conseils_pas_encore')}")
            st.write(t("conseils_attente", total=config.NOTES_POUR_ANALYSE))
            st.caption(t("conseils_compte", n=rapport.n_notes, total=config.NOTES_POUR_ANALYSE))
        _a_savoir()
        return

    conseils = generer_conseils(rapport)
    if not conseils:
        with carte("conseils_vide"):
            st.markdown(f"## {t('conseils_aucun_titre')}")
            st.write(t("conseils_aucun_texte"))
    for i, conseil in enumerate(conseils):
        with carte(f"conseil_{i}"):
            st.markdown(f"### {conseil.titre}")
            st.markdown(t("conseils_constat", constat=conseil.constat))
            st.markdown(conseil.texte)
            st.caption(conseil.detail)
    _a_savoir()
