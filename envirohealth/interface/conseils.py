"""Onglet « Mes conseils » : uniquement à partir des liens retenus."""

from __future__ import annotations

import streamlit as st

from .. import config
from ..analyse.conseils import generer_conseils
from ..analyse.phases import Rapport
from .style import carte


def _a_savoir() -> None:
    with carte("a_savoir"):
        st.markdown("### À savoir")
        st.write(config.AVERTISSEMENT_MEDICAL)


def afficher(rapport: Rapport) -> None:
    if rapport.phase != "analyse":
        with carte("conseils_vide"):
            st.markdown("## Pas encore de conseil")
            st.write("Vos conseils personnalisés apparaîtront ici après l'analyse de vos "
                     f"{config.NOTES_POUR_ANALYSE} jours de notes, et seulement si un lien fiable est trouvé.")
            st.caption(f"{rapport.n_notes} jour(s) de notes sur {config.NOTES_POUR_ANALYSE}")
        _a_savoir()
        return

    conseils = generer_conseils(rapport)
    if not conseils:
        with carte("conseils_vide"):
            st.markdown("## Pas de conseil personnalisé")
            st.write("Aucun déclencheur fiable n'a été trouvé : aucun conseil personnalisé n'est proposé. "
                     "Suivez le plan d'action établi avec votre médecin.")
    for i, conseil in enumerate(conseils):
        with carte(f"conseil_{i}"):
            st.markdown(f"### {conseil.titre}")
            st.markdown(f"**Constat :** {conseil.constat}")
            st.markdown(conseil.texte)
            st.caption(conseil.detail)
    _a_savoir()
