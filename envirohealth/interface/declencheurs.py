"""Onglet « Mes déclencheurs » : vue de départ, pistes ou analyse statistique."""

from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from .. import config
from ..analyse.phases import Rapport, ResultatTest
from ..collecte.synchronisation import journees_manquantes, synchroniser
from ..langues import nombre, nombre_court, t
from .composants import afficher_niveaux_du_jour, texte_erreur
from .style import carte, html


def _soupcons(rapport: Rapport) -> None:
    if rapport.soupcons:
        st.markdown(t("decl_soupcons", noms=" · ".join(config.FACTEURS[s].libelle for s in rapport.soupcons)))
    else:
        st.markdown(t("decl_sans_soupcon"))


def _donnees_manquantes(base, trace) -> None:
    """Propose de récupérer l'environnement manquant (sans réessayer en boucle à chaque affichage)."""
    manquantes = journees_manquantes(base)
    if not manquantes:
        return
    with carte("manquantes"):
        st.warning(t("decl_manquantes", n=len(manquantes)))
        if st.button(t("decl_recuperer")):
            with st.spinner(t("decl_appel")):
                resume = synchroniser(base, trace)
            if resume["erreurs"]:
                st.error(t("decl_echec", erreurs=" ; ".join(texte_erreur(e) for e in resume["erreurs"])))
            else:
                st.rerun()


def _niveaux(base, rapport: Rapport, est_demo: bool, trace, titre: str) -> None:
    with carte("niveaux"):
        st.markdown(f"### {titre}")
        afficher_niveaux_du_jour(base, est_demo, rapport.soupcons, trace)


def _vue_debut(base, rapport: Rapport, est_demo: bool, trace) -> None:
    with carte("attente"):
        st.markdown(f"## {t('decl_pas_encore')}")
        if rapport.n_notes == 0:
            st.write(t("decl_premiere_note"))
        else:
            st.write(t("decl_compte_debut", pistes=rapport.notes_avant_pistes, analyse=rapport.notes_avant_analyse))
        st.progress(rapport.n_notes / config.NOTES_POUR_PISTES,
                    text=t("decl_progression", n=rapport.n_notes, total=config.NOTES_POUR_PISTES))
        html(f'<p class="eh-muet">{escape(t("decl_trop_tot"))}</p>')
        _soupcons(rapport)
    _niveaux(base, rapport, est_demo, trace, t("decl_connus"))


def _vue_pistes(base, rapport: Rapport, est_demo: bool, trace) -> None:
    with carte("attente"):
        st.markdown(f"## {t('decl_pistes_titre')}")
        st.write(t("decl_pistes_texte", n=rapport.notes_avant_analyse))
        st.progress(rapport.n_notes / config.NOTES_POUR_ANALYSE,
                    text=t("decl_progression", n=rapport.n_notes, total=config.NOTES_POUR_ANALYSE))
        _soupcons(rapport)
    pistes = {p.facteur: p for p in rapport.pistes}
    for cle in rapport.soupcons:
        facteur = config.FACTEURS[cle]
        with carte(f"piste_{cle}"):
            st.markdown(f"**{facteur.libelle}** &nbsp; :orange-badge[{t('decl_confiance_faible')}]")
            piste = pistes.get(cle)
            if piste is None:
                st.write(t("decl_piste_vide"))
            elif not piste.nette:
                st.write(t("decl_piste_floue", rho=nombre(piste.rho, 2), n=piste.n))
            else:
                st.write(t("decl_piste", sens=piste.sens, moment=t(f"decalage_{piste.decalage}"),
                           rho=nombre(piste.rho, 2), n=piste.n))
                if piste.contraire_attendu:
                    st.caption(t("decl_piste_contraire"))
    _niveaux(base, rapport, est_demo, trace, t("decl_niveaux"))


def _tableau_resultats(resultats: list[ResultatTest]) -> pd.DataFrame:
    return pd.DataFrame([{
        t("decl_col_facteur"): r.libelle,
        t("decl_col_moment"): t(f"decalage_{r.decalage}"),
        t("decl_col_jours"): r.n,
        t("decl_col_rho"): nombre(r.rho, 2),
        t("decl_col_p_brute"): nombre(r.p_brute, 4) if r.teste else "—",
        t("decl_col_p_holm"): nombre(r.p_holm, 4) if r.teste else "—",
        t("decl_col_retenu"): t("oui") if r.retenu else (t("non") if r.teste else t("decl_non_teste")),
        t("decl_col_sens"): r.sens if r.teste else t("decl_insuffisant"),
    } for r in resultats])


def _vue_analyse(base, rapport: Rapport, est_demo: bool, trace) -> None:
    with carte("bilan"):
        if rapport.retenus:
            st.markdown(f"## {t('decl_vos_declencheurs')}")
            st.write(t("decl_analyse_sur", n=rapport.n_notes))
            _soupcons(rapport)
        else:
            st.markdown(f"## {t('decl_aucun_fiable')}")
            st.write(t("decl_aucun_texte", n=rapport.n_notes, seuil_p=nombre_court(config.SEUIL_P),
                       seuil_rho=nombre_court(config.SEUIL_RHO)))
            _soupcons(rapport)

    for r in rapport.retenus:
        with carte(f"retenu_{r.facteur}_{r.decalage}"):
            st.markdown(f"### {r.libelle} — {t(f'decalage_{r.decalage}')}")
            st.write(t("decl_retenu", sens=r.sens, rho=nombre(r.rho, 2), p=nombre(r.p_holm, 4), n=r.n))
            if r.contraire_attendu:
                st.warning(t("decl_retenu_contraire"))

    with carte("tests"):
        st.markdown(f"### {t('decl_tests_soupcons')}")
        if rapport.resultats_soupcons:
            st.dataframe(_tableau_resultats(rapport.resultats_soupcons), hide_index=True)
        else:
            st.caption(t("decl_aucun_soupcon"))
        st.markdown(f"### {t('decl_tests_autres')}")
        st.dataframe(_tableau_resultats(rapport.resultats_autres), hide_index=True)
        with st.expander(t("decl_lire")):
            st.markdown(t("decl_lire_texte", seuil_p=nombre_court(config.SEUIL_P),
                          seuil_rho=nombre_court(config.SEUIL_RHO), paires=config.PAIRES_MIN_TEST))
    _niveaux(base, rapport, est_demo, trace, t("decl_niveaux"))


def afficher(base, est_demo: bool, rapport: Rapport, trace) -> None:
    if not est_demo:
        _donnees_manquantes(base, trace)
    vues = {"debut": _vue_debut, "pistes": _vue_pistes, "analyse": _vue_analyse}
    vues[rapport.phase](base, rapport, est_demo, trace)
