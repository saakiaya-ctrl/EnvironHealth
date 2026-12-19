"""Onglet « Mes déclencheurs » : vue de départ, pistes ou analyse statistique."""

from __future__ import annotations

import math

import pandas as pd
import streamlit as st

from .. import config
from ..analyse.phases import Rapport, ResultatTest
from ..collecte.synchronisation import journees_manquantes, synchroniser
from .composants import afficher_niveaux_du_jour
from .style import carte, html


def _soupcons(rapport: Rapport) -> None:
    if rapport.soupcons:
        st.markdown("**Vos soupçons :** " + " · ".join(config.FACTEURS[s].libelle for s in rapport.soupcons))
    else:
        st.markdown("**Vos soupçons :** aucun (tous les facteurs seront examinés après 30 notes).")


def _donnees_manquantes(base, trace) -> None:
    """Propose de récupérer l'environnement manquant (sans réessayer en boucle à chaque affichage)."""
    manquantes = journees_manquantes(base)
    if not manquantes:
        return
    with carte("manquantes"):
        st.warning(f"Données d'environnement manquantes pour {len(manquantes)} journée(s).")
        if st.button("Récupérer les données manquantes"):
            with st.spinner("Appel à Open-Meteo…"):
                resume = synchroniser(base, trace)
            if resume["erreurs"]:
                st.error("Échec : " + " ; ".join(resume["erreurs"]))
            else:
                st.rerun()


def _niveaux(base, rapport: Rapport, est_demo: bool, trace, titre: str) -> None:
    with carte("niveaux"):
        st.markdown(f"### {titre}")
        afficher_niveaux_du_jour(base, est_demo, rapport.soupcons, trace)


def _vue_debut(base, rapport: Rapport, est_demo: bool, trace) -> None:
    with carte("attente"):
        st.markdown("## Pas encore de déclencheur")
        if rapport.n_notes == 0:
            st.write("Enregistrez votre première journée dans l'onglet Journal du soir pour commencer.")
        else:
            st.write(f"Encore {rapport.notes_avant_pistes} note(s) avant les premières pistes, "
                     f"et {rapport.notes_avant_analyse} avant l'analyse.")
        st.progress(rapport.n_notes / config.NOTES_POUR_PISTES,
                    text=f"{rapport.n_notes} note(s) sur {config.NOTES_POUR_PISTES}")
        html('<p class="eh-muet">Avant 30 jours, l\'application ne conclut pas : '
             "un lien trouvé trop tôt pourrait être dû au hasard.</p>")
        _soupcons(rapport)
    _niveaux(base, rapport, est_demo, trace, "Déclencheurs connus de l'asthme aujourd'hui")


def _vue_pistes(base, rapport: Rapport, est_demo: bool, trace) -> None:
    with carte("attente"):
        st.markdown("## Premières pistes")
        st.write(f"Encore {rapport.notes_avant_analyse} note(s) avant l'analyse statistique. "
                 "Les pistes ci-dessous ne concernent que vos soupçons et ne sont pas des conclusions.")
        st.progress(rapport.n_notes / config.NOTES_POUR_ANALYSE,
                    text=f"{rapport.n_notes} notes sur {config.NOTES_POUR_ANALYSE}")
        _soupcons(rapport)
    pistes = {p.facteur: p for p in rapport.pistes}
    for cle in rapport.soupcons:
        facteur = config.FACTEURS[cle]
        with carte(f"piste_{cle}"):
            st.markdown(f"**{facteur.libelle}** &nbsp; :orange-badge[Confiance faible]")
            piste = pistes.get(cle)
            if piste is None:
                st.write("Pas encore assez de données pour ce facteur.")
            elif not piste.nette:
                st.write(f"Pas de tendance nette pour l'instant (ρ = {piste.rho:.2f}, {piste.n} jours).")
            else:
                st.write(f"{piste.sens} ({config.DECALAGES[piste.decalage]}) — ρ = {piste.rho:.2f}, {piste.n} jours.")
                if piste.contraire_attendu:
                    st.caption("Ce sens est l'inverse de celui attendu. Il est affiché tel qu'observé.")
    _niveaux(base, rapport, est_demo, trace, "Niveaux du jour")


def _tableau_resultats(resultats: list[ResultatTest]) -> pd.DataFrame:
    def nombre(valeur, chiffres):
        return "—" if valeur is None or (isinstance(valeur, float) and math.isnan(valeur)) else f"{valeur:.{chiffres}f}"

    return pd.DataFrame([{
        "Facteur": r.libelle,
        "Moment": config.DECALAGES[r.decalage],
        "Jours": r.n,
        "ρ (Spearman)": nombre(r.rho, 2),
        "p brute": nombre(r.p_brute, 4) if r.teste else "—",
        "p Holm": nombre(r.p_holm, 4) if r.teste else "—",
        "Retenu": "Oui" if r.retenu else ("Non" if r.teste else "Non testé"),
        "Sens observé": r.sens if r.teste else "Données insuffisantes",
    } for r in resultats])


def _vue_analyse(base, rapport: Rapport, est_demo: bool, trace) -> None:
    with carte("bilan"):
        if rapport.retenus:
            st.markdown("## Vos déclencheurs")
            st.write(f"Analyse sur {rapport.n_notes} notes.")
            _soupcons(rapport)
        else:
            st.markdown("## Aucun déclencheur fiable")
            st.write(f"Analyse sur {rapport.n_notes} notes : aucun lien ne passe à la fois la correction "
                     f"de Holm (p < {config.SEUIL_P}) et le seuil |ρ| ≥ {config.SEUIL_RHO}. "
                     "Continuez à noter : plus de jours rendent l'analyse plus sensible.")
            _soupcons(rapport)

    for r in rapport.retenus:
        with carte(f"retenu_{r.facteur}_{r.decalage}"):
            st.markdown(f"### {r.libelle} — {config.DECALAGES[r.decalage]}")
            st.write(f"{r.sens}. ρ = {r.rho:.2f}, p corrigée (Holm) = {r.p_holm:.4f}, sur {r.n} jours.")
            if r.contraire_attendu:
                st.warning("Ce lien va dans le sens inverse de celui attendu. "
                           "Il est affiché tel qu'observé ; parlez-en à votre médecin.")

    with carte("tests"):
        st.markdown("### 1. Vos soupçons (testés en premier)")
        if rapport.resultats_soupcons:
            st.dataframe(_tableau_resultats(rapport.resultats_soupcons), hide_index=True)
        else:
            st.caption("Aucun soupçon choisi.")
        st.markdown("### 2. Autres facteurs")
        st.dataframe(_tableau_resultats(rapport.resultats_autres), hide_index=True)
        with st.expander("Comment lire ces résultats ?"):
            st.markdown(
                "- **ρ (Spearman)** va de -1 à 1 : positif, la gêne monte avec le facteur ; négatif, elle baisse.\n"
                "- Chaque facteur est testé **le jour même** et **la veille**.\n"
                "- La **correction de Holm** tient compte du nombre de tests : elle est appliquée séparément "
                "aux soupçons puis aux autres facteurs.\n"
                f"- Un lien est **retenu** si p corrigée < {config.SEUIL_P} et |ρ| ≥ {config.SEUIL_RHO}.\n"
                f"- Un test demande au moins {config.PAIRES_MIN_TEST} jours avec les deux valeurs "
                "(la veille du sommeil ou de l'activité n'existe que si la veille a été notée).\n"
                "- Un lien statistique n'est pas une preuve de cause."
            )
    _niveaux(base, rapport, est_demo, trace, "Niveaux du jour")


def afficher(base, est_demo: bool, rapport: Rapport, trace) -> None:
    if not est_demo:
        _donnees_manquantes(base, trace)
    vues = {"debut": _vue_debut, "pistes": _vue_pistes, "analyse": _vue_analyse}
    vues[rapport.phase](base, rapport, est_demo, trace)
