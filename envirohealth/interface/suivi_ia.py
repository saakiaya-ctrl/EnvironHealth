"""Onglet « Suivi de l'IA » : journal de chaque étape (données reçues, tests, résultats).

La base ne contient que des codes (étape, clé du message, détails). Tout est traduit
ici, dans la langue choisie au moment de l'affichage : une étape enregistrée en
français s'affiche en anglais si l'on change de langue, et inversement.
"""

from __future__ import annotations

import json
import string

import streamlit as st

from .. import config
from ..langues import date_affichee, date_heure_affichee, existe, langue_courante, nombre_court, t
from ..analyse.phases import phrase_sens
from ..lieu import Lieu
from .composants import resume_disponibilite, texte_erreur
from .style import carte, html

# Étapes enregistrées avant l'ajout des langues (texte français) -> code actuel.
ANCIENNES_ETAPES = {"Données": "donnees", "Analyse": "analyse", "Décision": "decision",
                    "Collecte": "collecte", "Stockage": "stockage", "Réglages": "reglages", "Démo": "demo"}

CHAMPS_DATE = {"date", "du", "au", "date_locale"}


def etape_lisible(code: str, langue: str | None = None) -> str:
    code = ANCIENNES_ETAPES.get(code, code)
    return t(f"etape_{code}", langue) if existe(f"etape_{code}") else str(code)


def _facteurs(codes) -> str:
    return ", ".join(config.FACTEURS[c].libelle if c in config.FACTEURS else str(c) for c in codes) or t("aucun")


def valeur_lisible(nom: str, valeur, details: dict | None = None) -> str:
    """Traduit une valeur enregistrée d'après le nom de son paramètre."""
    if valeur is None:
        return "—"
    if isinstance(valeur, bool):
        return t("oui") if valeur else t("non")
    if isinstance(valeur, (int, float)):
        return nombre_court(valeur)
    if nom == "facteur":
        return _facteurs([valeur])
    if nom in ("soupcons", "retires") and isinstance(valeur, list):
        return _facteurs(valeur)
    if nom in ("decalage", "famille", "phase", "raison", "scenario", "gene", "sommeil", "activite") \
            and existe(f"{nom}_{valeur}"):
        return t(f"{nom}_{valeur}")
    if nom in CHAMPS_DATE and isinstance(valeur, str):
        try:
            return date_affichee(valeur)
        except ValueError:
            return valeur
    if nom == "lieu" and isinstance(valeur, dict):
        return Lieu.depuis_dict(valeur).libelle
    if nom == "erreur" and isinstance(valeur, dict):
        return texte_erreur(valeur)
    if nom == "disponibilite" and isinstance(valeur, dict):
        return resume_disponibilite(valeur)
    if nom == "critere" and isinstance(valeur, dict):
        return t("critere_retenu", seuil_p=nombre_court(valeur.get("seuil_p")),
                 seuil_rho=nombre_court(valeur.get("seuil_rho")))
    if nom == "retenus" and isinstance(valeur, list):
        return " ; ".join(
            t("detail_lien", facteur=_facteurs([r["facteur"]]), decalage=t(f"decalage_{r['decalage']}"),
              rho=nombre_court(r["rho"]), p=nombre_court(r["p"]), sens=phrase_sens(r["facteur"], r["rho"]))
            for r in valeur)
    if nom == "tests" and isinstance(valeur, list):
        return " ; ".join(t("detail_test", facteur=_facteurs([r["facteur"]]),
                            decalage=t(f"decalage_{r['decalage']}"), p=nombre_court(r["p"])) for r in valeur)
    if nom in ("valeurs", "valeurs_manquantes") and isinstance(valeur, dict):
        return ", ".join(f"{t(f'variable_{k}') if existe(f'variable_{k}') else k}{t('separateur')}"
                         f"{valeur_lisible(k, v)}" for k, v in valeur.items())
    if isinstance(valeur, list):
        return ", ".join(valeur_lisible(nom, v) for v in valeur)
    if isinstance(valeur, dict):
        return ", ".join(f"{k}{t('separateur')}{valeur_lisible(k, v)}" for k, v in valeur.items())
    return str(valeur)


def _champs_du_message(modele: str) -> set[str]:
    return {nom for _, nom, _, _ in string.Formatter().parse(modele) if nom}


def ligne_lisible(etape: str, message: str, details) -> tuple[str, str, str]:
    """(étape, message, détails) traduits. Les lignes d'avant les langues sont gardées telles quelles."""
    try:
        contenu = json.loads(details) if isinstance(details, str) and details else {}
    except (TypeError, ValueError):
        contenu = {"": details}
    if not isinstance(contenu, dict):
        contenu = {"": contenu}

    if existe(message):
        valeurs = {nom: valeur_lisible(nom, v, contenu) for nom, v in contenu.items()}
        champs = _champs_du_message(t(message))
        texte = t(message, **{nom: valeurs.get(nom, "—") for nom in champs})
    else:   # ancienne ligne : message déjà rédigé
        valeurs = {nom: valeur_lisible(nom, v, contenu) for nom, v in contenu.items()}
        champs, texte = set(), str(message)

    morceaux = []
    for nom, valeur in valeurs.items():
        if nom in champs:
            continue   # déjà dans le message
        etiquette = t(f"detail_{nom}") if existe(f"detail_{nom}") else nom
        morceaux.append(f"{etiquette}{t('separateur')}{valeur}" if etiquette else valeur)
    return etape_lisible(etape), texte, " ; ".join(morceaux)


def afficher(base) -> None:
    with carte("suivi"):
        _contenu(base)


def _contenu(base) -> None:
    st.markdown(f"## {t('suivi_titre')}")
    html(f'<p class="eh-muet">{t("suivi_intro")}</p>')
    trace = base.lire_trace()
    if trace.empty:
        st.caption(t("suivi_vide"))
        return

    # Le filtre travaille sur les codes d'étape ; seuls les libellés sont traduits.
    trace["code"] = trace["etape"].map(lambda e: ANCIENNES_ETAPES.get(e, e))
    etapes = sorted(trace["code"].unique())
    # st.multiselect mémorise les libellés affichés, et Streamlit peut appeler format_func en
    # dehors du script : la langue est donc fixée ici. La clé dépend de la langue et des étapes
    # présentes, pour qu'un changement de langue ou de données (démo) ne vide pas le filtre.
    langue = langue_courante()
    choisies = st.multiselect(t("suivi_filtre"), etapes, default=etapes,
                              key=f"filtre_etapes_{langue}_{'-'.join(etapes)}",
                              format_func=lambda code: etape_lisible(code, langue))
    vue = trace[trace["code"].isin(choisies)]
    lignes = [ligne_lisible(l.etape, l.message, l.details) for l in vue.itertuples()]
    st.dataframe({
        t("suivi_col_date"): [date_heure_affichee(h) for h in vue["horodatage"]],
        t("suivi_col_etape"): [l[0] for l in lignes],
        t("suivi_col_message"): [l[1] for l in lignes],
        t("suivi_col_details"): [l[2] for l in lignes],
    }, hide_index=True)

    if st.button(t("suivi_vider")):
        base.vider_trace()
        base.ecrire_profil("signature_analyse", None)  # la prochaine analyse sera retracée
        st.rerun()
