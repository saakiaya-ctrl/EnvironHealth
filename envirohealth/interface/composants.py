"""Composants communs : choix du lieu, messages, niveaux du jour, disponibilité."""

from __future__ import annotations

from datetime import date, timedelta
from html import escape

import pandas as pd
import streamlit as st

from .. import config
from ..analyse.niveaux import cases_air, evaluer_niveaux
from ..collecte.geocodage import lieu_depuis_position, rechercher_lieux
from ..collecte.open_meteo import CollecteErreur, niveaux_du_jour, verifier_disponibilite
from ..lieu import Lieu

# ---------------------------------------------------------------------------
# Messages qui survivent à st.rerun()
# ---------------------------------------------------------------------------


def message_differe(texte: str, genre: str = "success") -> None:
    st.session_state.setdefault("messages_differes", []).append((genre, texte))


def afficher_messages_differes() -> None:
    for genre, texte in st.session_state.pop("messages_differes", []):
        getattr(st, genre)(texte)


# ---------------------------------------------------------------------------
# Disponibilité des variables
# ---------------------------------------------------------------------------


def facteur_disponible(cle: str, disponibilite: dict | None) -> bool:
    """Un facteur est proposé sauf si sa variable est absente pour le lieu."""
    variable = config.FACTEURS[cle].disponibilite
    return variable is None or (disponibilite or {}).get(variable, True)


def resume_disponibilite(disponibilite: dict | None) -> str:
    noms = {"pm25": "PM2.5", "pm10": "PM10", "pollen": "pollen", "uv": "indice UV",
            "temperature": "température", "humidite": "humidité"}
    if not disponibilite:
        return "Disponibilité inconnue."
    presentes = [noms[k] for k, v in disponibilite.items() if v and k in noms]
    absentes = [noms[k] for k, v in disponibilite.items() if not v and k in noms]
    texte = "Disponibles : " + (", ".join(presentes) or "aucune")
    if absentes:
        texte += " · Indisponibles : " + ", ".join(absentes)
    return texte


def choix_soupcons(options: list[str], defaut: list[str], cle: str) -> list[str] | None:
    """Pastilles à choix multiple. Renvoie None (et un message) au-delà de 3 soupçons."""
    choisis = st.pills(
        f"Choisissez jusqu'à {config.SOUPCONS_MAX} soupçons (facultatif)", options,
        selection_mode="multi", default=defaut, format_func=lambda c: config.FACTEURS[c].libelle, key=cle,
    ) or []
    if len(choisis) > config.SOUPCONS_MAX:
        st.error(f"{config.SOUPCONS_MAX} soupçons au maximum : retirez-en {len(choisis) - config.SOUPCONS_MAX}.")
        return None
    return list(choisis)


# ---------------------------------------------------------------------------
# Choix du lieu
# ---------------------------------------------------------------------------


@st.cache_data(ttl=3600, show_spinner=False)
def _rechercher(nom: str) -> list[dict]:
    return [lieu.vers_dict() for lieu in rechercher_lieux(nom)]


def selecteur_lieu(prefixe: str) -> Lieu | None:
    """Recherche d'une ville (plusieurs résultats) ou position du navigateur.

    Renvoie le lieu choisi, ou None tant que l'utilisateur n'a pas validé.
    """
    choisi = None
    nom = st.text_input("Rechercher une ville", key=f"{prefixe}_recherche",
                        placeholder="ex. : Lyon, Casablanca, Montréal…")
    if nom and len(nom.strip()) >= 2:
        try:
            resultats = _rechercher(nom.strip())
        except CollecteErreur as erreur:
            st.error(str(erreur))
            resultats = []
        if not resultats:
            st.warning("Aucun lieu trouvé. Vérifiez l'orthographe ou essayez un nom plus court.")
        else:
            lieux = [Lieu.depuis_dict(r) for r in resultats]
            indice = st.pills(
                "Résultats", range(len(lieux)), key=f"{prefixe}_resultat",
                format_func=lambda i: lieux[i].libelle,
            )
            if indice is not None:
                st.caption(f"Coordonnées : {lieux[indice].latitude}, {lieux[indice].longitude}")
            if st.button("Choisir ce lieu", key=f"{prefixe}_valider", type="primary",
                         disabled=indice is None):
                choisi = lieux[indice]

    with st.expander("Ou utiliser ma position (facultatif)"):
        try:
            from streamlit_geolocation import streamlit_geolocation
        except ImportError:
            st.caption("Le paquet streamlit-geolocation n'est pas installé : utilisez la recherche.")
        else:
            st.caption("Cliquez sur l'icône puis autorisez l'accès à votre position. "
                       "Si vous refusez, utilisez simplement la recherche ci-dessus.")
            position = streamlit_geolocation() or {}
            latitude, longitude = position.get("latitude"), position.get("longitude")
            if latitude is not None and longitude is not None:
                lieu_position = lieu_depuis_position(latitude, longitude)
                st.write(f"Position détectée (arrondie) : {lieu_position.latitude}, {lieu_position.longitude}")
                if st.button("Utiliser cette position", key=f"{prefixe}_position"):
                    choisi = lieu_position
            elif position.get("error"):
                st.info("Position refusée ou indisponible : utilisez la recherche ci-dessus.")
    return choisi


def appliquer_lieu(base, lieu: Lieu, trace) -> bool:
    """Vérifie les variables disponibles pour le lieu, puis l'enregistre comme lieu actuel."""
    try:
        with st.spinner("Vérification des données disponibles pour ce lieu…"):
            disponibilite = verifier_disponibilite(lieu.latitude, lieu.longitude)
    except CollecteErreur as erreur:
        st.error(f"Impossible de vérifier ce lieu : {erreur}")
        trace.noter("Collecte", "Échec de la vérification du lieu", {"lieu": lieu.libelle, "erreur": str(erreur)})
        return False

    base.ecrire_profil("lieu", lieu.vers_dict())
    base.ecrire_profil("disponibilite", disponibilite)
    trace.noter("Réglages", f"Lieu choisi : {lieu.libelle}",
                {"latitude": lieu.latitude, "longitude": lieu.longitude, "disponibilite": disponibilite})
    message_differe(f"Lieu enregistré : {lieu.libelle}. {resume_disponibilite(disponibilite)}")

    # Un soupçon dont la variable n'existe pas pour ce lieu est retiré.
    soupcons = base.lire_profil("soupcons", [])
    retires = [s for s in soupcons if not facteur_disponible(s, disponibilite)]
    if retires:
        base.ecrire_profil("soupcons", [s for s in soupcons if s not in retires])
        noms = ", ".join(config.FACTEURS[s].libelle for s in retires)
        trace.noter("Réglages", "Soupçon(s) retiré(s) : donnée indisponible pour ce lieu", {"retires": noms})
        message_differe(f"{noms} n'est pas mesuré pour ce lieu : retiré de vos soupçons.", "warning")
    elif not disponibilite.get("pollen"):
        message_differe("Le pollen n'est pas mesuré pour ce lieu (Open-Meteo ne le fournit qu'en Europe) : "
                        "il ne peut pas être choisi comme soupçon.", "info")
    return True


# ---------------------------------------------------------------------------
# Niveaux du jour
# ---------------------------------------------------------------------------


@st.cache_data(ttl=1800, show_spinner=False)
def _niveaux_en_ligne(latitude: float, longitude: float, _trace) -> tuple[str, dict]:
    """Niveaux du jour (mis en cache 30 min) ; la trace n'est écrite qu'au vrai appel."""
    jour, valeurs = niveaux_du_jour(latitude, longitude)
    _trace.noter("Collecte", f"Niveaux du jour reçus pour ({latitude}, {longitude})",
                 {"date_locale": jour, **{k: valeurs.get(k) for k in config.SEUILS}})
    return jour, valeurs


def valeurs_du_jour(base, est_demo: bool, trace) -> tuple[str, dict] | None:
    """Valeurs d'environnement du jour pour le lieu actuel (dernier jour fictif en démo)."""
    lieu = base.lieu_actuel()
    if lieu is None:
        return None
    if est_demo:
        environnement = base.lire_environnement()
        if environnement.empty:
            return None
        derniere = environnement.iloc[-1]
        return str(derniere["date"]), derniere.to_dict()
    try:
        return _niveaux_en_ligne(lieu.latitude, lieu.longitude, trace)
    except CollecteErreur as erreur:
        st.warning(f"Niveaux du jour indisponibles : {erreur}")
        return None


def afficher_niveaux_du_jour(base, est_demo: bool, soupcons: list[str], trace) -> None:
    """Tableau des déclencheurs connus de l'asthme, avec le niveau du jour et le seuil."""
    lieu = base.lieu_actuel()
    if lieu is None:
        st.info("Choisissez un lieu dans Réglages pour voir les niveaux du jour.")
        return
    du_jour = valeurs_du_jour(base, est_demo, trace)
    if du_jour is None:
        return
    jour, valeurs = du_jour
    st.markdown(f"**Niveaux du {pd.to_datetime(jour).strftime('%d/%m/%Y')} — {lieu.libelle}**")
    lignes = evaluer_niveaux(valeurs, soupcons, base.lire_profil("disponibilite"))
    st.dataframe(pd.DataFrame(lignes), hide_index=True)
    st.caption("⭐ = un de vos soupçons. « OMS » : valeurs guides de l'OMS 2021. "
               "« Repère » : pas de seuil OMS, valeur indicative. Les PM10 sont affichées mais "
               "seules les PM2.5 sont testées. Les valeurs du jour en cours incluent des prévisions.")


def air_aujourdhui(base, est_demo: bool) -> None:
    """Encadré « L'air aujourd'hui » : six cases lues dans la table environnement (aucun appel à l'API).

    On affiche la dernière journée enregistrée pour le lieu actuel, au plus tard aujourd'hui.
    """
    lieu = base.lieu_actuel()
    if lieu is None:
        st.caption("Choisissez d'abord un lieu.")
        return
    limite = (date.today() + timedelta(days=1)).isoformat()   # tolérance de fuseau horaire
    valeurs = base.environnement_recent(lieu.latitude, lieu.longitude, limite)
    if valeurs is None:
        st.caption("Aucune donnée enregistrée pour ce lieu. Elles apparaîtront après "
                   "votre première journée notée.")
        return

    tuiles = []
    for case in cases_air(valeurs, base.lire_profil("disponibilite")):
        classe = {"alerte": "eh-case-alerte", "indisponible": "eh-case-indispo"}.get(case.etat, "")
        tuiles.append(
            f'<div class="{classe}"><span class="eh-muet">{escape(case.nom)}</span>'
            f'<b>{escape(case.valeur)}</b><span class="eh-statut">{escape(case.statut)}</span></div>'
        )
    st.markdown(f'<div class="eh-air">{"".join(tuiles)}</div>', unsafe_allow_html=True)

    jour = pd.to_datetime(valeurs["date"]).strftime("%d/%m/%Y")
    if est_demo:
        detail = f"Dernier jour fictif, {jour}. Données fictives"
    elif valeurs.get("provisoire"):
        detail = f"Journée du {jour} en cours (mesures et prévisions). Source : Open-Meteo"
    else:
        detail = f"Journée du {jour}. Source : Open-Meteo"
    st.markdown(
        f'<p class="eh-muet" style="margin:10px 0 0">{escape(lieu.libelle)} · {detail}. '
        "Orange : au-dessus d'un seuil OMS (PM, UV) ou d'un repère (température, humidité, pollen).</p>",
        unsafe_allow_html=True,
    )
