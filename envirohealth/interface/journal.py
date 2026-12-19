"""Onglet « Journal du soir » : saisie, « Comment ça marche », l'air aujourd'hui, calendrier, historique."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from .. import config
from ..collecte.synchronisation import synchroniser
from .composants import air_aujourdhui, message_differe
from .style import calendrier_html, carte, html

CLES_SAISIE = ("j_gene", "j_sommeil", "j_activite")


def _enregistrer(base, trace) -> None:
    """Rappel du bouton : enregistre la note, récupère l'environnement, vide les pastilles."""
    etat = st.session_state
    lieu = base.lieu_actuel()
    jour: date = etat.get("j_date") or date.today()
    remplace = base.enregistrer_journal(jour.isoformat(), etat["j_gene"], etat["j_sommeil"],
                                        etat["j_activite"], lieu)
    trace.noter("Stockage", f"Note {'remplacée' if remplace else 'enregistrée'} pour le {jour:%d/%m/%Y}",
                {"gene": etat["j_gene"], "sommeil": etat["j_sommeil"],
                 "activite": etat["j_activite"], "lieu": lieu.libelle})
    resume = synchroniser(base, trace)
    message_differe("Journée remplacée" if remplace else "Journée enregistrée", "toast")
    if resume["erreurs"]:
        message_differe("Air et météo non récupérés pour l'instant : vous pourrez réessayer "
                        "depuis « Mes déclencheurs ».", "warning")
    # Les pastilles reviennent à vide, comme dans la maquette.
    for cle in CLES_SAISIE:
        etat[cle] = None


def _formulaire(base, trace, n_notes: int) -> None:
    lieu = base.lieu_actuel()
    if n_notes == 0:
        st.markdown("## Bienvenue")
        html('<p class="eh-muet">Notez votre première journée. Cela prend 20 secondes.</p>')
    else:
        st.markdown("## Ma journée")
        html('<p class="eh-muet">Notez votre journée chaque soir.</p>')

    gene = st.pills("Toux ou gêne respiratoire aujourd'hui", list(config.GENE),
                    format_func=config.GENE_LIBELLES.get, key="j_gene")
    sommeil = st.pills("Sommeil de la nuit dernière", list(config.SOMMEIL),
                       format_func=config.SOMMEIL_LIBELLES.get, key="j_sommeil")
    activite = st.pills("Activité en extérieur", list(config.ACTIVITE),
                        format_func=config.ACTIVITE_LIBELLES.get, key="j_activite")
    st.date_input("Jour noté", value=date.today(), max_value=date.today(), format="DD/MM/YYYY", key="j_date")
    st.caption(f"Lieu de ce jour : {lieu.libelle} (modifiable dans Réglages).")
    st.button("Enregistrer ma journée", type="primary",
              disabled=None in (gene, sommeil, activite),
              on_click=_enregistrer, args=(base, trace))


def _historique(journal: pd.DataFrame) -> None:
    if journal.empty:
        st.caption("Aucune note pour l'instant.")
        return
    tableau = pd.DataFrame({
        "Date": pd.to_datetime(journal["date"]).dt.strftime("%d/%m/%Y"),
        "Gêne": journal["gene"].map(config.GENE_LIBELLES),
        "Sommeil": journal["sommeil"].map(config.SOMMEIL_LIBELLES),
        "Activité en extérieur": journal["activite"].map(config.ACTIVITE_LIBELLES),
        "Lieu": journal["lieu_nom"] + ", " + journal["lieu_pays"].fillna(""),
    }).iloc[::-1]
    st.dataframe(tableau, hide_index=True)


def afficher(base, est_demo: bool, trace) -> None:
    journal = base.lire_journal()
    n_notes = len(journal)

    gauche, droite = st.columns([1.2, 1])
    with gauche, carte("journal"):
        if est_demo:
            st.markdown("## Journal du soir")
            st.info("Mode démo : le journal est fictif et ne peut pas être modifié.")
        elif base.lieu_actuel() is None:
            st.markdown("## Journal du soir")
            st.warning("Choisissez d'abord un lieu dans Réglages.")
        else:
            _formulaire(base, trace, n_notes)

    with droite:
        with carte("comment"):
            st.markdown("### Comment ça marche")
            html('<ol class="eh-etapes"><li>Vous notez vos symptômes chaque soir.</li>'
                 "<li>L'application ajoute l'air et la météo de votre ville.</li>"
                 "<li>Après 30 jours, elle cherche ce qui déclenche vos crises.</li></ol>")
        with carte("air"):
            st.markdown("### L'air aujourd'hui")
            air_aujourdhui(base, est_demo)

    with carte("calendrier"):
        st.markdown("## Mon calendrier de 30 jours")
        html('<p class="eh-muet">Chaque case est un jour. Notez votre journée chaque soir pour la remplir. '
             "La case entourée est la prochaine à remplir.</p>")
        genes = {ligne.date: config.GENE[ligne.gene] for ligne in journal.itertuples()}
        if n_notes == 0:
            st.markdown("**Aucun jour noté pour l'instant (0 sur 30)**")
        elif n_notes >= config.NOTES_POUR_ANALYSE:
            st.markdown(f"**{n_notes} jours notés : l'analyse est active.** Le calendrier montre les 30 derniers jours.")
        else:
            st.markdown(f"**{n_notes} jour{'s' if n_notes > 1 else ''} noté{'s' if n_notes > 1 else ''} "
                        f"sur {config.NOTES_POUR_ANALYSE}**")
        html(calendrier_html(genes))

    with carte("notes"):
        st.markdown("### Mes notes")
        _historique(journal)
