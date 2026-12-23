"""Onglet « Journal du soir » : saisie, « Comment ça marche », l'air aujourd'hui, calendrier, historique."""

from __future__ import annotations

from datetime import date
from html import escape

import pandas as pd
import streamlit as st

from .. import config
from ..collecte.synchronisation import synchroniser
from ..langues import date_affichee, langue_courante, t
from ..lieu import traduire_nom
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
    # Seuls des codes sont enregistrés (« forte », « 6_8 »…) : ils sont traduits à l'affichage.
    trace.noter("stockage", "trace_note_remplacee" if remplace else "trace_note_enregistree",
                {"date": jour.isoformat(), "gene": etat["j_gene"], "sommeil": etat["j_sommeil"],
                 "activite": etat["j_activite"], "lieu": lieu.vers_dict()})
    resume = synchroniser(base, trace)
    message_differe("journal_remplacee" if remplace else "journal_enregistree", "toast")
    if resume["erreurs"]:
        message_differe("journal_sync_echec", "warning")
    # Les pastilles reviennent à vide, comme dans la maquette.
    for cle in CLES_SAISIE:
        etat[cle] = None


def _formulaire(base, trace, n_notes: int) -> None:
    lieu = base.lieu_actuel()
    if n_notes == 0:
        st.markdown(f"## {t('bienvenue')}")
        html(f'<p class="eh-muet">{escape(t("journal_premiere"))}</p>')
    else:
        st.markdown(f"## {t('journal_ma_journee')}")
        html(f'<p class="eh-muet">{escape(t("journal_chaque_soir"))}</p>')

    # Les options sont des codes ; seuls les libellés affichés sont traduits.
    gene = st.pills(t("journal_gene"), list(config.GENE),
                    format_func=lambda c: t(f"gene_{c}"), key="j_gene")
    sommeil = st.pills(t("journal_sommeil"), list(config.SOMMEIL),
                       format_func=lambda c: t(f"sommeil_{c}"), key="j_sommeil")
    activite = st.pills(t("journal_activite"), list(config.ACTIVITE),
                        format_func=lambda c: t(f"activite_{c}"), key="j_activite")
    # Le sélecteur de date de Streamlit n'accepte que des formats numériques.
    format_date = "DD/MM/YYYY" if langue_courante() == "fr" else "MM/DD/YYYY"
    st.date_input(t("journal_jour"), value=date.today(), max_value=date.today(), format=format_date, key="j_date")
    st.caption(t("journal_lieu_du_jour", lieu=lieu.libelle))
    st.button(t("journal_enregistrer"), type="primary",
              disabled=None in (gene, sommeil, activite),
              on_click=_enregistrer, args=(base, trace))


def _historique(journal: pd.DataFrame) -> None:
    if journal.empty:
        st.caption(t("journal_aucune_note"))
        return

    def lieu(ligne) -> str:
        return ", ".join(traduire_nom(m) for m in (ligne.lieu_nom, ligne.lieu_pays) if m)

    # La base ne contient que des codes : tout est traduit ici, dans la langue choisie.
    tableau = pd.DataFrame({
        t("journal_col_date"): journal["date"].map(date_affichee),
        t("journal_col_gene"): journal["gene"].map(lambda c: t(f"gene_{c}")),
        t("journal_col_sommeil"): journal["sommeil"].map(lambda c: t(f"sommeil_{c}")),
        t("journal_col_activite"): journal["activite"].map(lambda c: t(f"activite_{c}")),
        t("journal_col_lieu"): [lieu(ligne) for ligne in journal.itertuples()],
    }).iloc[::-1]
    st.dataframe(tableau, hide_index=True)


def afficher(base, est_demo: bool, trace) -> None:
    journal = base.lire_journal()
    n_notes = len(journal)

    gauche, droite = st.columns([1.2, 1])
    with gauche, carte("journal"):
        if est_demo:
            st.markdown(f"## {t('journal_titre')}")
            st.info(t("journal_demo"))
        elif base.lieu_actuel() is None:
            st.markdown(f"## {t('journal_titre')}")
            st.warning(t("journal_sans_lieu"))
        else:
            _formulaire(base, trace, n_notes)

    with droite:
        with carte("comment"):
            st.markdown(f"### {t('comment_titre')}")
            etapes = "".join(f"<li>{escape(t(f'comment_{i}'))}</li>" for i in (1, 2, 3))
            html(f'<ol class="eh-etapes">{etapes}</ol>')
        with carte("air"):
            st.markdown(f"### {t('air_titre')}")
            air_aujourdhui(base, est_demo)

    with carte("calendrier"):
        st.markdown(f"## {t('calendrier_titre')}")
        html(f'<p class="eh-muet">{escape(t("calendrier_aide"))}</p>')
        genes = {ligne.date: config.GENE[ligne.gene] for ligne in journal.itertuples()}
        if n_notes == 0:
            st.markdown(f"**{t('calendrier_vide')}**")
        elif n_notes >= config.NOTES_POUR_ANALYSE:
            st.markdown(t("calendrier_actif", n=n_notes))
        else:
            cle = "calendrier_un" if n_notes == 1 else "calendrier_plusieurs"
            st.markdown(f"**{t(cle, n=n_notes, total=config.NOTES_POUR_ANALYSE)}**")
        html(calendrier_html(genes))

    with carte("notes"):
        st.markdown(f"### {t('notes_titre')}")
        _historique(journal)
