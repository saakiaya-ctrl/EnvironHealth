"""EnviroHealth Analyst : point d'entrée Streamlit.

Lancement : streamlit run app.py
"""

import streamlit as st

from envirohealth import config
from envirohealth.analyse.phases import analyser
from envirohealth.interface import accueil, conseils, declencheurs, etat, journal, reglages, suivi_ia
from envirohealth.interface.composants import afficher_messages_differes
from envirohealth.interface.style import appliquer_style, pied_de_page

st.set_page_config(page_title="EnviroHealth Analyst", page_icon="🫁", layout="centered",
                   initial_sidebar_state="collapsed")
appliquer_style()

mode_app = config.mode_application()
base, est_demo = etat.barre_superieure(mode_app)
trace = etat.trace_pour(base)

# Premier lancement : lieu puis soupçons (jamais en mode démo, déjà configuré).
if not est_demo and not base.lire_profil("configuration_terminee", False):
    accueil.afficher(base, trace)
    pied_de_page(config.AVERTISSEMENT_MEDICAL)
    st.stop()

afficher_messages_differes()
onglets = st.tabs(["Journal du soir", "Mes déclencheurs", "Mes conseils", "Suivi de l'IA", "Réglages"])

with onglets[0]:
    journal.afficher(base, est_demo, trace)

# L'analyse est calculée après une éventuelle nouvelle note.
rapport = analyser(base, trace)

with onglets[1]:
    declencheurs.afficher(base, est_demo, rapport, trace)
with onglets[2]:
    conseils.afficher(rapport)
with onglets[3]:
    suivi_ia.afficher(base)
with onglets[4]:
    reglages.afficher(base, est_demo, mode_app, trace)

pied_de_page(config.AVERTISSEMENT_MEDICAL)
