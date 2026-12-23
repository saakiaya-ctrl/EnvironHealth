"""Apparence de l'application, reprise de la maquette : polices, cartes, pastilles, calendrier.

Les couleurs de base sont dans .streamlit/config.toml ; ce module ajoute le CSS
que le thème Streamlit ne couvre pas, et les petits blocs HTML (en-tête, air, calendrier).
"""

from __future__ import annotations

from datetime import date, timedelta
from html import escape

import streamlit as st

from ..langues import date_affichee, t

# Palette de la maquette.
ENCRE = "#12303a"
MUET = "#5b727a"
LIGNE = "#d5e0e3"
ACCENT = "#1f7a8c"
ACCENT_DOUX = "#d9eef2"
OK = "#2e7d5b"
OK_DOUX = "#dff1e8"
ALERTE = "#c98a1b"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;700&family=Figtree:wght@400;500;600&display=swap');

/* Polices : Figtree pour le texte, Bricolage Grotesque pour les titres */
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea,
.stApp button, .stApp [data-testid="stMarkdownContainer"] {{
  font-family: 'Figtree', system-ui, sans-serif;
}}
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .eh-titre {{
  font-family: 'Bricolage Grotesque', 'Figtree', sans-serif !important;
  letter-spacing: -.01em; color: {ENCRE};
}}
.stApp h2 {{ font-size: 24px !important; }}
.stApp h3 {{ font-size: 18px !important; }}
.stApp h4 {{ font-size: 16px !important; }}

/* Page centrée, comme la maquette (860 px) ; pas de barre latérale */
.block-container {{ max-width: 900px; padding-top: 2rem; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{ display: none; }}
header[data-testid="stHeader"] {{ background: transparent; }}

/* Cartes blanches arrondies */
div[class*="st-key-carte"] {{
  background: #ffffff;
  border: 1px solid {LIGNE} !important;
  border-radius: 14px !important;
  padding: 20px !important;
}}

/* Onglets */
.stTabs [data-baseweb="tab-list"] {{ gap: 4px; border-bottom: 1px solid {LIGNE}; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 600; font-size: 15px; padding: 10px 14px; }}
.stTabs [data-baseweb="tab"] p {{ font-size: 15px; font-weight: 600; }}

/* Libellés des champs : comme les sous-titres h3 de la maquette */
[data-testid="stWidgetLabel"] p {{
  font-family: 'Bricolage Grotesque', 'Figtree', sans-serif; font-weight: 600; font-size: 16px; color: {ENCRE};
}}

/* Boutons et pastilles */
.stButton button, .stFormSubmitButton button {{ border-radius: 10px; font-weight: 600; }}
button[data-variant="pills"] {{
  border-radius: 999px; padding: 7px 16px; font-size: 15px; font-weight: 500;
  background: #fff; border: 1px solid {LIGNE}; color: {ENCRE};
}}
/* Pastille choisie : pleine, comme dans la maquette */
button[data-variant="pills"][data-selected="true"],
button[data-variant="segmented_control"][data-selected="true"] {{
  background: {ACCENT} !important; border-color: {ACCENT} !important;
}}
button[data-variant="pills"][data-selected="true"] *,
button[data-variant="segmented_control"][data-selected="true"] * {{ color: #fff !important; }}

/* En-tête */
.eh-entete {{ display: flex; gap: 10px; align-items: center; }}
.eh-logo {{ width: 38px; height: 38px; border-radius: 10px; background: {ACCENT};
  display: grid; place-items: center; color: #fff; font-size: 20px; flex: none; }}
.eh-entete h1 {{ font-size: 20px !important; margin: 0; padding: 0; }}
.eh-entete small {{ color: {MUET}; display: block; font-size: 13px; line-height: 1.35; }}

.eh-muet {{ color: {MUET}; font-size: 14px; }}

/* Encadré « L'air aujourd'hui » */
.eh-air {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
.eh-air div {{ background: {ACCENT_DOUX}; border-radius: 10px; padding: 10px 12px; }}
.eh-air b {{ display: block; font: 700 20px 'Bricolage Grotesque', sans-serif; color: {ENCRE}; }}
.eh-air .eh-statut {{ display: block; font-size: 13px; font-weight: 600; color: {ACCENT}; }}
/* Au-dessus d'un seuil ou d'un repère : orange, comme l'encadré d'alerte de la maquette */
.eh-air div.eh-case-alerte {{ background: color-mix(in srgb, {ALERTE} 20%, #fff); }}
.eh-air div.eh-case-alerte .eh-statut {{ color: #8a5a0b; }}
/* Donnée inexistante pour ce lieu : gris */
.eh-air div.eh-case-indispo {{ background: #e9eef0; }}
.eh-air div.eh-case-indispo b, .eh-air div.eh-case-indispo .eh-statut {{ color: {MUET}; }}

/* Calendrier de 30 jours */
.eh-cal {{ display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; max-width: 520px; }}
.eh-dh {{ font-size: 12px; color: {MUET}; text-align: center; font-weight: 500; }}
.eh-jour {{ aspect-ratio: 1; border: 1px solid {LIGNE}; border-radius: 8px; display: grid;
  place-items: center; font-size: 13px; position: relative; background: #fff; color: {ENCRE}; }}
.eh-jour small {{ position: absolute; top: 1px; left: 3px; font-size: 9px; color: {MUET}; }}
.eh-jour.eh-auj {{ outline: 2px solid {ACCENT}; outline-offset: 1px; font-weight: 600; }}
.eh-l0 {{ background: {OK_DOUX}; }}
.eh-l1 {{ background: color-mix(in srgb, {ACCENT} 35%, #fff); }}
.eh-l2 {{ background: color-mix(in srgb, {ACCENT} 65%, #fff); }}
.eh-l3 {{ background: {ACCENT}; color: #fff; }}
.eh-jour.eh-l3 small {{ color: #fff; }}
.eh-leg {{ display: flex; flex-wrap: wrap; gap: 14px; margin-top: 14px; font-size: 13px; color: {MUET}; }}
.eh-leg span {{ display: flex; align-items: center; gap: 6px; }}
.eh-sw {{ width: 14px; height: 14px; border-radius: 4px; border: 1px solid {LIGNE}; display: inline-block; }}

/* Étapes « Comment ça marche » */
.eh-etapes {{ margin: 8px 0 0; padding-left: 20px; }}
.eh-etapes li {{ margin: 6px 0; }}

/* Pied de page */
.eh-pied {{ font-size: 13px; color: {MUET}; margin-top: 24px; border-top: 1px solid {LIGNE}; padding-top: 12px; }}
.eh-pied a {{ color: {ACCENT}; }}
</style>
"""


def appliquer_style() -> None:
    """Charge les polices Google Fonts et le CSS de la maquette."""
    st.markdown(CSS, unsafe_allow_html=True)


def carte(nom: str):
    """Carte blanche arrondie : un conteneur bordé dont la clé commence par « carte »."""
    return st.container(border=True, key=f"carte_{nom}")


def html(contenu: str) -> None:
    st.markdown(contenu, unsafe_allow_html=True)


def entete(lieu_libelle: str | None) -> None:
    """Logo, titre, sous-titre et lieu (sous le titre)."""
    ligne_lieu = f"<small>{escape(lieu_libelle)}</small>" if lieu_libelle else ""
    html(
        '<div class="eh-entete"><div class="eh-logo" aria-hidden="true">🫁</div><div>'
        f'<h1>EnviroHealth Analyst</h1><small>{escape(t("app_sous_titre"))}</small>'
        f"{ligne_lieu}</div></div>"
    )


def pied_de_page() -> None:
    """Source des données et avertissement médical, dans la langue choisie."""
    html(
        f'<div class="eh-pied">{escape(t("pied_source"))} '
        '<a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a><br>'
        f'{escape(t("avertissement_medical"))}</div>'
    )


# ---------------------------------------------------------------------------
# Calendrier de 30 jours
# ---------------------------------------------------------------------------


def debut_calendrier(dates_notees: list[str], aujourd_hui: date) -> date:
    """Le calendrier commence au premier jour noté (ou aujourd'hui), puis glisse
    pour toujours contenir aujourd'hui quand plus de 30 jours se sont écoulés."""
    if not dates_notees:
        return aujourd_hui
    debut = date.fromisoformat(min(dates_notees))
    return max(debut, aujourd_hui - timedelta(days=29))


def calendrier_html(genes_par_date: dict[str, int], aujourd_hui: date | None = None) -> str:
    """Grille de 30 cases : couleur selon la gêne notée, case d'aujourd'hui entourée si elle est à remplir."""
    aujourd_hui = aujourd_hui or date.today()
    debut = debut_calendrier(list(genes_par_date), aujourd_hui)
    morceaux = [f'<b class="eh-dh">{escape(t(f"jour_{j}"))}</b>' for j in range(1, 8)]
    morceaux += ["<i></i>"] * debut.weekday()   # décalage pour commencer au bon jour de la semaine
    for i in range(30):
        jour = debut + timedelta(days=i)
        classes = "eh-jour"
        niveau = genes_par_date.get(jour.isoformat())
        if niveau is not None:
            classes += f" eh-l{niveau}"
        elif jour == aujourd_hui:
            classes += " eh-auj"
        etiquette = escape(t(f"mois_{jour.month}")) if (i == 0 or jour.day == 1) else ""
        morceaux.append(f'<div class="{classes}" title="{escape(date_affichee(jour))}">'
                        f"<small>{etiquette}</small>{jour.day}</div>")
    legende = (
        '<div class="eh-leg">'
        f'<span><i class="eh-sw" style="background:#fff"></i>{escape(t("legende_a_venir"))}</span>'
        f'<span><i class="eh-sw eh-l0"></i>{escape(t("legende_aucune"))}</span>'
        f'<span><i class="eh-sw eh-l1"></i>{escape(t("gene_legere"))}</span>'
        f'<span><i class="eh-sw eh-l2"></i>{escape(t("gene_moyenne"))}</span>'
        f'<span><i class="eh-sw eh-l3"></i>{escape(t("gene_forte"))}</span></div>'
    )
    return f'<div class="eh-cal">{"".join(morceaux)}</div>{legende}'
