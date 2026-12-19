"""Onglet « Suivi de l'IA » : journal de chaque étape (données reçues, tests, résultats)."""

from __future__ import annotations

import json

import streamlit as st

from .style import carte, html


def _lisible(details) -> str:
    """Affiche le JSON des détails sous une forme compacte."""
    if not isinstance(details, str) or not details:   # NaN quand il n'y a pas de détails
        return ""
    try:
        contenu = json.loads(details)
    except (TypeError, ValueError):
        return str(details)
    if isinstance(contenu, dict):
        return " ; ".join(f"{cle} : {valeur}" for cle, valeur in contenu.items())
    return str(contenu)


def afficher(base) -> None:
    with carte("suivi"):
        _contenu(base)


def _contenu(base) -> None:
    st.markdown("## Ce que fait l'IA")
    html('<p class="eh-muet">Chaque étape est enregistrée ici, pour que vous puissiez vérifier '
         "ce qui se passe : données reçues, tests effectués, corrections, décisions.</p>")
    trace = base.lire_trace()
    if trace.empty:
        st.caption("Rien à afficher pour l'instant. Les étapes apparaîtront dès votre première journée enregistrée.")
        return

    etapes = sorted(trace["etape"].unique())
    choisies = st.multiselect("Filtrer par étape", etapes, default=etapes, key="filtre_etapes")
    vue = trace[trace["etape"].isin(choisies)].copy()
    vue["details"] = vue["details"].map(_lisible)
    vue = vue.rename(columns={"horodatage": "Date et heure", "etape": "Étape",
                              "message": "Message", "details": "Détails"})
    st.dataframe(vue[["Date et heure", "Étape", "Message", "Détails"]], hide_index=True)

    if st.button("Vider le suivi"):
        base.vider_trace()
        base.ecrire_profil("signature_analyse", None)  # la prochaine analyse sera retracée
        st.rerun()
