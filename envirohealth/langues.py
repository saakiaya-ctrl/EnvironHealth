"""Langues de l'application (français et anglais) : traductions et formats.

Toutes les phrases affichées passent par `t(cle)`. La base de données ne contient
que des codes (« forte », « j1 », « trace_test_spearman »…) : un texte est traduit
au moment de l'affichage, dans la langue choisie à ce moment-là.

La langue active est lue dans st.session_state (une valeur par session) ; hors de
Streamlit (tests, scripts), c'est la langue par défaut (anglais), sauf avec
`utiliser_langue("fr")`.
"""

from __future__ import annotations

import math
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date, datetime

LANGUES = {"fr": "FR", "en": "EN"}
LANGUE_PAR_DEFAUT = "en"   # tout nouvel utilisateur commence en anglais
CLE_SESSION = "langue"

_langue_forcee: ContextVar[str | None] = ContextVar("langue_forcee", default=None)


# ---------------------------------------------------------------------------
# Traductions : clé -> {"fr": texte, "en": texte}
# Les {noms} entre accolades sont remplacés par les paramètres donnés à t().
# ---------------------------------------------------------------------------

TRADUCTIONS: dict[str, dict[str, str]] = {
    # ------------------------------------------------------------ général
    "app_sous_titre": {"fr": "Trouvez ce qui déclenche vos crises",
                       "en": "Find out what triggers your attacks"},
    "langue": {"fr": "Langue", "en": "Language"},
    "oui": {"fr": "Oui", "en": "Yes"},
    "non": {"fr": "Non", "en": "No"},
    "aucun": {"fr": "Aucun", "en": "None"},
    "aucune": {"fr": "aucune", "en": "none"},
    "et": {"fr": "et", "en": "and"},
    "separateur": {"fr": " : ", "en": ": "},
    "pied_source": {"fr": "Données météo et qualité de l'air :",
                    "en": "Weather and air quality data:"},
    "avertissement_medical": {
        "fr": "EnviroHealth Analyst ne remplace pas un avis médical. Les liens trouvés sont "
              "statistiques et ne prouvent pas une cause. Ne modifiez jamais votre traitement "
              "sans en parler à votre médecin. En cas de crise grave, appelez les urgences.",
        "en": "EnviroHealth Analyst does not replace medical advice. The links it finds are "
              "statistical and do not prove a cause. Never change your treatment without "
              "talking to your doctor. In case of a severe attack, call emergency services.",
    },

    # ------------------------------------------------------------ onglets
    "onglet_journal": {"fr": "Journal du soir", "en": "Evening journal"},
    "onglet_declencheurs": {"fr": "Mes déclencheurs", "en": "My triggers"},
    "onglet_conseils": {"fr": "Mes conseils", "en": "My advice"},
    "onglet_suivi": {"fr": "Suivi de l'IA", "en": "AI log"},
    "onglet_reglages": {"fr": "Réglages", "en": "Settings"},

    # ------------------------------------------------------------ barre du haut et mode démo
    "donnees": {"fr": "Données", "en": "Data"},
    "donnees_perso": {"fr": "Mes données", "en": "My data"},
    "donnees_demo": {"fr": "Mode démo", "en": "Demo mode"},
    "scenario_choix": {"fr": "Scénario de démonstration", "en": "Demo scenario"},
    "scenario_court_declencheur": {"fr": "Déclencheur trouvé", "en": "Trigger found"},
    "scenario_court_aucun_lien": {"fr": "Aucun lien", "en": "No link"},
    "scenario_declencheur": {"fr": "Un déclencheur à trouver (PM2.5 de la veille)",
                             "en": "A trigger to find (PM2.5 of the day before)"},
    "scenario_aucun_lien": {"fr": "Aucun lien (gêne au hasard)",
                            "en": "No link (random symptoms)"},
    "demo_bandeau": {"fr": "Mode démo : 30 jours fictifs, générés sans appel à l'API. "
                           "Vos vraies données ne sont pas modifiées.",
                     "en": "Demo mode: 30 fictional days, generated without any API call. "
                           "Your real data is not changed."},
    "cloud_bandeau": {"fr": "Version en ligne : vos notes restent dans cette session et seront "
                            "perdues à sa fermeture.",
                      "en": "Online version: your notes stay in this session and will be lost "
                            "when it closes."},
    "lieu_demo_nom": {"fr": "Ville fictive", "en": "Fictional town"},
    "lieu_demo_region": {"fr": "Démo", "en": "Demo"},
    "lieu_demo_pays": {"fr": "Pays imaginaire", "en": "Imaginary country"},
    "lieu_ma_position": {"fr": "Ma position", "en": "My location"},

    # ------------------------------------------------------------ réponses du journal
    "gene_aucune": {"fr": "Aucune", "en": "None"},
    "gene_legere": {"fr": "Légère", "en": "Mild"},
    "gene_moyenne": {"fr": "Moyenne", "en": "Moderate"},
    "gene_forte": {"fr": "Forte", "en": "Severe"},
    "sommeil_moins_6": {"fr": "Moins de 6 h", "en": "Under 6 h"},
    "sommeil_6_8": {"fr": "6 à 8 h", "en": "6 to 8 h"},
    "sommeil_plus_8": {"fr": "Plus de 8 h", "en": "Over 8 h"},
    "activite_aucune": {"fr": "Aucune", "en": "None"},
    "activite_marche": {"fr": "Marche", "en": "Walking"},
    "activite_sport": {"fr": "Sport", "en": "Sport"},

    # ------------------------------------------------------------ facteurs
    "facteur_pollution": {"fr": "Pollution (PM2.5)", "en": "Pollution (PM2.5)"},
    "facteur_pollution_haut": {"fr": "les particules fines PM2.5 sont élevées",
                               "en": "fine particles (PM2.5) are high"},
    "facteur_pollution_bas": {"fr": "les particules fines PM2.5 sont basses",
                              "en": "fine particles (PM2.5) are low"},
    "facteur_pollen": {"fr": "Pollen", "en": "Pollen"},
    "facteur_pollen_haut": {"fr": "il y a beaucoup de pollen", "en": "there is a lot of pollen"},
    "facteur_pollen_bas": {"fr": "il y a peu de pollen", "en": "there is little pollen"},
    "facteur_air_froid": {"fr": "Air froid (température minimale)", "en": "Cold air (minimum temperature)"},
    "facteur_air_froid_haut": {"fr": "il fait plus doux", "en": "it is milder"},
    "facteur_air_froid_bas": {"fr": "il fait plus froid", "en": "it is colder"},
    "facteur_humidite": {"fr": "Humidité", "en": "Humidity"},
    "facteur_humidite_haut": {"fr": "l'air est humide", "en": "the air is humid"},
    "facteur_humidite_bas": {"fr": "l'air est sec", "en": "the air is dry"},
    "facteur_manque_sommeil": {"fr": "Manque de sommeil", "en": "Lack of sleep"},
    "facteur_manque_sommeil_haut": {"fr": "vous avez peu dormi", "en": "you slept little"},
    "facteur_manque_sommeil_bas": {"fr": "vous avez bien dormi", "en": "you slept well"},
    "facteur_sport_exterieur": {"fr": "Sport en extérieur", "en": "Outdoor exercise"},
    "facteur_sport_exterieur_haut": {"fr": "vous avez eu une activité physique en extérieur",
                                     "en": "you were physically active outdoors"},
    "facteur_sport_exterieur_bas": {"fr": "vous n'avez pas eu d'activité physique en extérieur",
                                    "en": "you were not physically active outdoors"},
    "facteur_uv": {"fr": "Indice UV", "en": "UV index"},
    "facteur_uv_haut": {"fr": "l'indice UV est élevé", "en": "the UV index is high"},
    "facteur_uv_bas": {"fr": "l'indice UV est bas", "en": "the UV index is low"},

    "decalage_j0": {"fr": "le jour même", "en": "same day"},
    "decalage_j1": {"fr": "la veille", "en": "day before"},
    "sens_phrase": {"fr": "Votre gêne est plus forte quand {situation}",
                    "en": "Your symptoms are worse when {situation}"},
    "sens_aucun": {"fr": "Pas de sens mesurable", "en": "No measurable direction"},
    "famille_soupcons": {"fr": "soupçons", "en": "suspicions"},
    "famille_autres": {"fr": "autres facteurs", "en": "other factors"},
    "phase_debut": {"fr": "départ", "en": "start"},
    "phase_pistes": {"fr": "pistes", "en": "leads"},
    "phase_analyse": {"fr": "analyse", "en": "analysis"},

    # ------------------------------------------------------------ seuils et niveaux
    "seuil_pm25": {"fr": "Particules fines PM2.5", "en": "Fine particles PM2.5"},
    "seuil_pm25_note": {"fr": "Valeur guide OMS 2021, moyenne sur 24 h",
                        "en": "WHO 2021 guideline, 24-hour mean"},
    "seuil_pm10": {"fr": "Particules PM10", "en": "Particles PM10"},
    "seuil_pm10_note": {"fr": "Valeur guide OMS 2021, moyenne sur 24 h (affiché, non testé)",
                        "en": "WHO 2021 guideline, 24-hour mean (shown, not tested)"},
    "seuil_pollen": {"fr": "Pollen (total)", "en": "Pollen (total)"},
    "seuil_pollen_note": {"fr": "Pas de seuil OMS ; repère d'allergologie",
                          "en": "No WHO threshold; allergy reference value"},
    "seuil_temp_min": {"fr": "Température minimale", "en": "Minimum temperature"},
    "seuil_temp_min_note": {"fr": "Pas de seuil OMS ; air froid en dessous de 10 °C",
                            "en": "No WHO threshold; cold air below 10 °C"},
    "seuil_humidite": {"fr": "Humidité relative", "en": "Relative humidity"},
    "seuil_humidite_note": {"fr": "Pas de seuil OMS ; zone confortable 30-70 %",
                            "en": "No WHO threshold; comfortable range 30-70 %"},
    "seuil_uv": {"fr": "Indice UV (max)", "en": "UV index (max)"},
    "seuil_uv_note": {"fr": "Échelle OMS : élevé à partir de 6", "en": "WHO scale: high from 6"},
    "source_oms": {"fr": "OMS", "en": "WHO"},
    "source_repere": {"fr": "Repère", "en": "Reference"},
    "uv_faible": {"fr": "Faible", "en": "Low"},
    "uv_modere": {"fr": "Modéré", "en": "Moderate"},
    "uv_eleve": {"fr": "Élevé", "en": "High"},
    "uv_tres_eleve": {"fr": "Très élevé", "en": "Very high"},
    "uv_extreme": {"fr": "Extrême", "en": "Extreme"},

    "niveaux_col_facteur": {"fr": "Facteur", "en": "Factor"},
    "niveaux_col_soupcon": {"fr": "Votre soupçon", "en": "Your suspicion"},
    "niveaux_col_niveau": {"fr": "Niveau du jour", "en": "Today's level"},
    "niveaux_col_reference": {"fr": "Référence", "en": "Reference"},
    "niveaux_col_source": {"fr": "Source", "en": "Source"},
    "niveaux_col_situation": {"fr": "Situation", "en": "Status"},
    "niveaux_col_note": {"fr": "Note", "en": "Note"},
    "situation_indisponible": {"fr": "Donnée indisponible", "en": "Data unavailable"},
    "situation_au_dessus": {"fr": "Au-dessus du seuil", "en": "Above threshold"},
    "situation_en_dessous": {"fr": "En dessous du seuil", "en": "Below threshold"},
    "situation_norme": {"fr": "Dans la norme", "en": "Within range"},

    "case_temperature": {"fr": "Température", "en": "Temperature"},
    "case_humidite": {"fr": "Humidité", "en": "Humidity"},
    "case_uv": {"fr": "Indice UV", "en": "UV index"},
    "case_pollen": {"fr": "Pollen", "en": "Pollen"},
    "case_manquante": {"fr": "Donnée manquante", "en": "Missing data"},
    "case_au_dessus_oms": {"fr": "Au-dessus du seuil OMS ({seuil})", "en": "Above WHO threshold ({seuil})"},
    "case_sous_oms": {"fr": "Sous le seuil OMS ({seuil})", "en": "Below WHO threshold ({seuil})"},
    "case_air_froid": {"fr": "Air froid (min. < {seuil} °C)", "en": "Cold air (min. < {seuil} °C)"},
    "case_pas_air_froid": {"fr": "Pas d'air froid (min. ≥ {seuil} °C)", "en": "No cold air (min. ≥ {seuil} °C)"},
    "case_air_humide": {"fr": "Air humide (> {seuil} %)", "en": "Humid air (> {seuil} %)"},
    "case_air_sec": {"fr": "Air sec (< {seuil} %)", "en": "Dry air (< {seuil} %)"},
    "case_confortable": {"fr": "Zone confortable ({bas}-{haut} %)", "en": "Comfortable range ({bas}-{haut} %)"},
    "case_uv_echelle": {"fr": "{niveau} (échelle OMS)", "en": "{niveau} (WHO scale)"},
    "case_indisponible": {"fr": "Indisponible ici", "en": "Not available here"},
    "case_au_dessus_repere": {"fr": "Au-dessus du repère ({seuil})", "en": "Above reference ({seuil})"},
    "case_sous_repere": {"fr": "Sous le repère ({seuil})", "en": "Below reference ({seuil})"},

    # ------------------------------------------------------------ calendrier
    "mois_1": {"fr": "janv.", "en": "Jan"}, "mois_2": {"fr": "févr.", "en": "Feb"},
    "mois_3": {"fr": "mars", "en": "Mar"}, "mois_4": {"fr": "avr.", "en": "Apr"},
    "mois_5": {"fr": "mai", "en": "May"}, "mois_6": {"fr": "juin", "en": "Jun"},
    "mois_7": {"fr": "juil.", "en": "Jul"}, "mois_8": {"fr": "août", "en": "Aug"},
    "mois_9": {"fr": "sept.", "en": "Sep"}, "mois_10": {"fr": "oct.", "en": "Oct"},
    "mois_11": {"fr": "nov.", "en": "Nov"}, "mois_12": {"fr": "déc.", "en": "Dec"},
    "jour_1": {"fr": "Lun", "en": "Mon"}, "jour_2": {"fr": "Mar", "en": "Tue"},
    "jour_3": {"fr": "Mer", "en": "Wed"}, "jour_4": {"fr": "Jeu", "en": "Thu"},
    "jour_5": {"fr": "Ven", "en": "Fri"}, "jour_6": {"fr": "Sam", "en": "Sat"},
    "jour_7": {"fr": "Dim", "en": "Sun"},
    "legende_a_venir": {"fr": "À venir", "en": "Upcoming"},
    "legende_aucune": {"fr": "Aucune gêne", "en": "No symptoms"},

    # ------------------------------------------------------------ accueil
    "bienvenue": {"fr": "Bienvenue", "en": "Welcome"},
    "accueil_intro": {
        "fr": "Chaque soir, vous notez votre gêne respiratoire, votre sommeil et votre activité. "
              "L'application ajoute la pollution, le pollen et la météo de votre ville, puis cherche, "
              "au fil des semaines, ce qui semble déclencher vos crises.",
        "en": "Every evening, you record your breathing symptoms, your sleep and your activity. "
              "The app adds the pollution, pollen and weather of your town, then looks, week after "
              "week, for what seems to trigger your attacks.",
    },
    "accueil_etape_ville": {"fr": "1. Votre ville", "en": "1. Your town"},
    "accueil_etape_soupcons": {"fr": "2. Vos soupçons", "en": "2. Your suspicions"},
    "accueil_lieu": {"fr": "Lieu : {lieu}", "en": "Location: {lieu}"},
    "accueil_autre_lieu": {"fr": "Choisir un autre lieu", "en": "Choose another location"},
    "accueil_exclus": {"fr": "{noms} : donnée indisponible pour ce lieu, ne peut pas être choisi.",
                       "en": "{noms}: data not available for this location, cannot be chosen."},
    "accueil_soupcons_aide": {
        "fr": "Vos soupçons seront testés en premier. Les autres facteurs seront aussi examinés "
              "après 30 notes. Les soupçons sont fixés dès la première note, pour que l'analyse "
              "reste honnête.",
        "en": "Your suspicions will be tested first. The other factors will also be examined "
              "after 30 notes. Suspicions are locked from the first note, so the analysis stays honest.",
    },
    "accueil_commencer": {"fr": "Commencer", "en": "Start"},

    # ------------------------------------------------------------ soupçons et lieu
    "soupcons_choix": {"fr": "Choisissez jusqu'à {maximum} soupçons (facultatif)",
                       "en": "Choose up to {maximum} suspicions (optional)"},
    "soupcons_trop": {"fr": "{maximum} soupçons au maximum : retirez-en {surplus}.",
                      "en": "{maximum} suspicions at most: remove {surplus}."},
    "dispo_inconnue": {"fr": "Disponibilité inconnue.", "en": "Availability unknown."},
    "dispo_presentes": {"fr": "Disponibles : {noms}", "en": "Available: {noms}"},
    "dispo_absentes": {"fr": " · Indisponibles : {noms}", "en": " · Not available: {noms}"},
    "variable_pm25": {"fr": "PM2.5", "en": "PM2.5"},
    "variable_pm10": {"fr": "PM10", "en": "PM10"},
    "variable_pollen": {"fr": "pollen", "en": "pollen"},
    "variable_uv": {"fr": "indice UV", "en": "UV index"},
    "variable_temperature": {"fr": "température", "en": "temperature"},
    "variable_temp_min": {"fr": "température min.", "en": "min. temperature"},
    "variable_humidite": {"fr": "humidité", "en": "humidity"},
    "lieu_recherche": {"fr": "Rechercher une ville", "en": "Search for a town"},
    "lieu_exemple": {"fr": "ex. : Lyon, Casablanca, Montréal…", "en": "e.g. London, Casablanca, Montreal…"},
    "lieu_aucun_resultat": {"fr": "Aucun lieu trouvé. Vérifiez l'orthographe ou essayez un nom plus court.",
                            "en": "No location found. Check the spelling or try a shorter name."},
    "lieu_resultats": {"fr": "Résultats", "en": "Results"},
    "lieu_coordonnees": {"fr": "Coordonnées : {latitude}, {longitude}", "en": "Coordinates: {latitude}, {longitude}"},
    "lieu_choisir": {"fr": "Choisir ce lieu", "en": "Choose this location"},
    "lieu_position_titre": {"fr": "Ou utiliser ma position (facultatif)", "en": "Or use my location (optional)"},
    "lieu_position_absent": {"fr": "Le paquet streamlit-geolocation n'est pas installé : utilisez la recherche.",
                             "en": "The streamlit-geolocation package is not installed: use the search."},
    "lieu_position_aide": {"fr": "Cliquez sur l'icône puis autorisez l'accès à votre position. "
                                 "Si vous refusez, utilisez simplement la recherche ci-dessus.",
                           "en": "Click the icon, then allow access to your location. "
                                 "If you refuse, simply use the search above."},
    "lieu_position_detectee": {"fr": "Position détectée (arrondie) : {latitude}, {longitude}",
                               "en": "Detected location (rounded): {latitude}, {longitude}"},
    "lieu_position_utiliser": {"fr": "Utiliser cette position", "en": "Use this location"},
    "lieu_position_refusee": {"fr": "Position refusée ou indisponible : utilisez la recherche ci-dessus.",
                              "en": "Location refused or unavailable: use the search above."},
    "lieu_verification": {"fr": "Vérification des données disponibles pour ce lieu…",
                          "en": "Checking the data available for this location…"},
    "lieu_verification_echec": {"fr": "Impossible de vérifier ce lieu : {erreur}",
                                "en": "Unable to check this location: {erreur}"},
    "lieu_enregistre": {"fr": "Lieu enregistré : {lieu}. {disponibilite}",
                        "en": "Location saved: {lieu}. {disponibilite}"},
    "lieu_soupcon_retire": {"fr": "{noms} n'est pas mesuré pour ce lieu : retiré de vos soupçons.",
                            "en": "{noms} is not measured for this location: removed from your suspicions."},
    "lieu_pas_de_pollen": {"fr": "Le pollen n'est pas mesuré pour ce lieu (Open-Meteo ne le fournit qu'en "
                                 "Europe) : il ne peut pas être choisi comme soupçon.",
                           "en": "Pollen is not measured for this location (Open-Meteo only provides it in "
                                 "Europe): it cannot be chosen as a suspicion."},

    # ------------------------------------------------------------ erreurs de collecte
    "erreur_appel": {"fr": "Appel à Open-Meteo impossible : {detail}", "en": "Unable to call Open-Meteo: {detail}"},
    "erreur_refus": {"fr": "Open-Meteo a refusé la requête : {detail}", "en": "Open-Meteo rejected the request: {detail}"},
    "erreur_aucune_donnee": {"fr": "Aucune donnée reçue pour aujourd'hui.", "en": "No data received for today."},
    "erreur_geocodage": {"fr": "Recherche de lieu impossible : {detail}", "en": "Location search failed: {detail}"},

    # ------------------------------------------------------------ niveaux du jour
    "niveaux_choisir_lieu": {"fr": "Choisissez un lieu dans Réglages pour voir les niveaux du jour.",
                             "en": "Choose a location in Settings to see today's levels."},
    "niveaux_indisponibles": {"fr": "Niveaux du jour indisponibles : {erreur}",
                              "en": "Today's levels unavailable: {erreur}"},
    "niveaux_titre_tableau": {"fr": "Niveaux du {date} — {lieu}", "en": "Levels on {date} — {lieu}"},
    "niveaux_legende": {
        "fr": "⭐ = un de vos soupçons. « OMS » : valeurs guides de l'OMS 2021. « Repère » : pas de seuil "
              "OMS, valeur indicative. Les PM10 sont affichées mais seules les PM2.5 sont testées. Les "
              "valeurs du jour en cours incluent des prévisions.",
        "en": "⭐ = one of your suspicions. “WHO”: WHO 2021 guidelines. “Reference”: no WHO threshold, "
              "indicative value. PM10 is shown but only PM2.5 is tested. Values for the current day "
              "include forecasts.",
    },
    "air_choisir_lieu": {"fr": "Choisissez d'abord un lieu.", "en": "Choose a location first."},
    "air_aucune_donnee": {"fr": "Aucune donnée enregistrée pour ce lieu. Elles apparaîtront après votre "
                                "première journée notée.",
                          "en": "No data saved for this location yet. It will appear after your first "
                                "recorded day."},
    "air_demo": {"fr": "Dernier jour fictif, {date}. Données fictives", "en": "Last fictional day, {date}. Fictional data"},
    "air_en_cours": {"fr": "Journée du {date} en cours (mesures et prévisions). Source : Open-Meteo",
                     "en": "Day of {date} in progress (measurements and forecasts). Source: Open-Meteo"},
    "air_jour": {"fr": "Journée du {date}. Source : Open-Meteo", "en": "Day of {date}. Source: Open-Meteo"},
    "air_legende": {"fr": "Orange : au-dessus d'un seuil OMS (PM, UV) ou d'un repère (température, humidité, pollen).",
                    "en": "Orange: above a WHO threshold (PM, UV) or a reference value (temperature, humidity, pollen)."},

    # ------------------------------------------------------------ journal
    "journal_titre": {"fr": "Journal du soir", "en": "Evening journal"},
    "journal_demo": {"fr": "Mode démo : le journal est fictif et ne peut pas être modifié.",
                     "en": "Demo mode: the journal is fictional and cannot be changed."},
    "journal_sans_lieu": {"fr": "Choisissez d'abord un lieu dans Réglages.",
                          "en": "Choose a location in Settings first."},
    "journal_premiere": {"fr": "Notez votre première journée. Cela prend 20 secondes.",
                         "en": "Record your first day. It takes 20 seconds."},
    "journal_ma_journee": {"fr": "Ma journée", "en": "My day"},
    "journal_chaque_soir": {"fr": "Notez votre journée chaque soir.", "en": "Record your day every evening."},
    "journal_gene": {"fr": "Toux ou gêne respiratoire aujourd'hui", "en": "Cough or breathing discomfort today"},
    "journal_sommeil": {"fr": "Sommeil de la nuit dernière", "en": "Sleep last night"},
    "journal_activite": {"fr": "Activité en extérieur", "en": "Outdoor activity"},
    "journal_jour": {"fr": "Jour noté", "en": "Day recorded"},
    "journal_lieu_du_jour": {"fr": "Lieu de ce jour : {lieu} (modifiable dans Réglages).",
                             "en": "Location for this day: {lieu} (can be changed in Settings)."},
    "journal_enregistrer": {"fr": "Enregistrer ma journée", "en": "Save my day"},
    "journal_enregistree": {"fr": "Journée enregistrée", "en": "Day saved"},
    "journal_remplacee": {"fr": "Journée remplacée", "en": "Day replaced"},
    "journal_sync_echec": {"fr": "Air et météo non récupérés pour l'instant : vous pourrez réessayer depuis "
                                 "« Mes déclencheurs ».",
                           "en": "Air and weather not retrieved for now: you can try again from “My triggers”."},
    "journal_aucune_note": {"fr": "Aucune note pour l'instant.", "en": "No notes yet."},
    "journal_col_date": {"fr": "Date", "en": "Date"},
    "journal_col_gene": {"fr": "Gêne", "en": "Symptoms"},
    "journal_col_sommeil": {"fr": "Sommeil", "en": "Sleep"},
    "journal_col_activite": {"fr": "Activité en extérieur", "en": "Outdoor activity"},
    "journal_col_lieu": {"fr": "Lieu", "en": "Location"},
    "comment_titre": {"fr": "Comment ça marche", "en": "How it works"},
    "comment_1": {"fr": "Vous notez vos symptômes chaque soir.", "en": "You record your symptoms every evening."},
    "comment_2": {"fr": "L'application ajoute l'air et la météo de votre ville.",
                  "en": "The app adds the air and weather of your town."},
    "comment_3": {"fr": "Après 30 jours, elle cherche ce qui déclenche vos crises.",
                  "en": "After 30 days, it looks for what triggers your attacks."},
    "air_titre": {"fr": "L'air aujourd'hui", "en": "Today's air"},
    "calendrier_titre": {"fr": "Mon calendrier de 30 jours", "en": "My 30-day calendar"},
    "calendrier_aide": {"fr": "Chaque case est un jour. Notez votre journée chaque soir pour la remplir. "
                              "La case entourée est la prochaine à remplir.",
                        "en": "Each square is a day. Record your day every evening to fill it in. "
                              "The circled square is the next one to fill."},
    "calendrier_vide": {"fr": "Aucun jour noté pour l'instant (0 sur 30)", "en": "No day recorded yet (0 of 30)"},
    "calendrier_actif": {"fr": "**{n} jours notés : l'analyse est active.** Le calendrier montre les 30 derniers jours.",
                         "en": "**{n} days recorded: the analysis is active.** The calendar shows the last 30 days."},
    "calendrier_un": {"fr": "1 jour noté sur {total}", "en": "1 day recorded out of {total}"},
    "calendrier_plusieurs": {"fr": "{n} jours notés sur {total}", "en": "{n} days recorded out of {total}"},
    "notes_titre": {"fr": "Mes notes", "en": "My notes"},

    # ------------------------------------------------------------ déclencheurs
    "decl_soupcons": {"fr": "**Vos soupçons :** {noms}", "en": "**Your suspicions:** {noms}"},
    "decl_sans_soupcon": {"fr": "**Vos soupçons :** aucun (tous les facteurs seront examinés après 30 notes).",
                          "en": "**Your suspicions:** none (all factors will be examined after 30 notes)."},
    "decl_manquantes": {"fr": "Données d'environnement manquantes pour {n} journée(s).",
                        "en": "Environmental data missing for {n} day(s)."},
    "decl_recuperer": {"fr": "Récupérer les données manquantes", "en": "Retrieve missing data"},
    "decl_appel": {"fr": "Appel à Open-Meteo…", "en": "Calling Open-Meteo…"},
    "decl_echec": {"fr": "Échec : {erreurs}", "en": "Failed: {erreurs}"},
    "decl_pas_encore": {"fr": "Pas encore de déclencheur", "en": "No trigger yet"},
    "decl_premiere_note": {"fr": "Enregistrez votre première journée dans l'onglet Journal du soir pour commencer.",
                           "en": "Save your first day in the Evening journal tab to get started."},
    "decl_compte_debut": {"fr": "Encore {pistes} note(s) avant les premières pistes, et {analyse} avant l'analyse.",
                          "en": "{pistes} more note(s) before the first leads, and {analyse} before the analysis."},
    "decl_progression": {"fr": "{n} note(s) sur {total}", "en": "{n} note(s) out of {total}"},
    "decl_trop_tot": {"fr": "Avant 30 jours, l'application ne conclut pas : un lien trouvé trop tôt pourrait "
                            "être dû au hasard.",
                      "en": "Before 30 days, the app draws no conclusion: a link found too early could be "
                            "due to chance."},
    "decl_connus": {"fr": "Déclencheurs connus de l'asthme aujourd'hui", "en": "Known asthma triggers today"},
    "decl_niveaux": {"fr": "Niveaux du jour", "en": "Today's levels"},
    "decl_pistes_titre": {"fr": "Premières pistes", "en": "First leads"},
    "decl_pistes_texte": {"fr": "Encore {n} note(s) avant l'analyse statistique. Les pistes ci-dessous ne "
                                "concernent que vos soupçons et ne sont pas des conclusions.",
                          "en": "{n} more note(s) before the statistical analysis. The leads below only "
                                "concern your suspicions and are not conclusions."},
    "decl_confiance_faible": {"fr": "Confiance faible", "en": "Low confidence"},
    "decl_piste_vide": {"fr": "Pas encore assez de données pour ce facteur.",
                        "en": "Not enough data for this factor yet."},
    "decl_piste_floue": {"fr": "Pas de tendance nette pour l'instant (ρ = {rho}, {n} jours).",
                         "en": "No clear trend for now (ρ = {rho}, {n} days)."},
    "decl_piste": {"fr": "{sens} ({moment}) — ρ = {rho}, {n} jours.",
                   "en": "{sens} ({moment}) — ρ = {rho}, {n} days."},
    "decl_piste_contraire": {"fr": "Ce sens est l'inverse de celui attendu. Il est affiché tel qu'observé.",
                             "en": "This direction is the opposite of the expected one. It is shown as observed."},
    "decl_col_facteur": {"fr": "Facteur", "en": "Factor"},
    "decl_col_moment": {"fr": "Moment", "en": "Timing"},
    "decl_col_jours": {"fr": "Jours", "en": "Days"},
    "decl_col_rho": {"fr": "ρ (Spearman)", "en": "ρ (Spearman)"},
    "decl_col_p_brute": {"fr": "p brute", "en": "raw p"},
    "decl_col_p_holm": {"fr": "p Holm", "en": "Holm p"},
    "decl_col_retenu": {"fr": "Retenu", "en": "Retained"},
    "decl_col_sens": {"fr": "Sens observé", "en": "Observed direction"},
    "decl_non_teste": {"fr": "Non testé", "en": "Not tested"},
    "decl_insuffisant": {"fr": "Données insuffisantes", "en": "Insufficient data"},
    "decl_vos_declencheurs": {"fr": "Vos déclencheurs", "en": "Your triggers"},
    "decl_analyse_sur": {"fr": "Analyse sur {n} notes.", "en": "Analysis of {n} notes."},
    "decl_aucun_fiable": {"fr": "Aucun déclencheur fiable", "en": "No reliable trigger"},
    "decl_aucun_texte": {"fr": "Analyse sur {n} notes : aucun lien ne passe à la fois la correction de Holm "
                               "(p < {seuil_p}) et le seuil |ρ| ≥ {seuil_rho}. Continuez à noter : plus de "
                               "jours rendent l'analyse plus sensible.",
                         "en": "Analysis of {n} notes: no link passes both the Holm correction "
                               "(p < {seuil_p}) and the |ρ| ≥ {seuil_rho} threshold. Keep recording: more "
                               "days make the analysis more sensitive."},
    "decl_retenu": {"fr": "{sens}. ρ = {rho}, p corrigée (Holm) = {p}, sur {n} jours.",
                    "en": "{sens}. ρ = {rho}, corrected p (Holm) = {p}, over {n} days."},
    "decl_retenu_contraire": {"fr": "Ce lien va dans le sens inverse de celui attendu. Il est affiché tel "
                                    "qu'observé ; parlez-en à votre médecin.",
                              "en": "This link goes in the opposite direction to the expected one. It is "
                                    "shown as observed; talk to your doctor about it."},
    "decl_tests_soupcons": {"fr": "1. Vos soupçons (testés en premier)", "en": "1. Your suspicions (tested first)"},
    "decl_aucun_soupcon": {"fr": "Aucun soupçon choisi.", "en": "No suspicion chosen."},
    "decl_tests_autres": {"fr": "2. Autres facteurs", "en": "2. Other factors"},
    "decl_lire": {"fr": "Comment lire ces résultats ?", "en": "How to read these results?"},
    "decl_lire_texte": {
        "fr": "- **ρ (Spearman)** va de -1 à 1 : positif, la gêne monte avec le facteur ; négatif, elle baisse.\n"
              "- Chaque facteur est testé **le jour même** et **la veille**.\n"
              "- La **correction de Holm** tient compte du nombre de tests : elle est appliquée séparément "
              "aux soupçons puis aux autres facteurs.\n"
              "- Un lien est **retenu** si p corrigée < {seuil_p} et |ρ| ≥ {seuil_rho}.\n"
              "- Un test demande au moins {paires} jours avec les deux valeurs (la veille du sommeil ou de "
              "l'activité n'existe que si la veille a été notée).\n"
              "- Un lien statistique n'est pas une preuve de cause.",
        "en": "- **ρ (Spearman)** ranges from -1 to 1: positive, symptoms rise with the factor; negative, "
              "they fall.\n"
              "- Each factor is tested on the **same day** and the **day before**.\n"
              "- The **Holm correction** accounts for the number of tests: it is applied separately to the "
              "suspicions and then to the other factors.\n"
              "- A link is **retained** if corrected p < {seuil_p} and |ρ| ≥ {seuil_rho}.\n"
              "- A test needs at least {paires} days with both values (sleep or activity of the day "
              "before only exists if that day was recorded).\n"
              "- A statistical link is not proof of a cause.",
    },

    # ------------------------------------------------------------ conseils
    "conseils_a_savoir": {"fr": "À savoir", "en": "Good to know"},
    "conseils_pas_encore": {"fr": "Pas encore de conseil", "en": "No advice yet"},
    "conseils_attente": {"fr": "Vos conseils personnalisés apparaîtront ici après l'analyse de vos {total} "
                               "jours de notes, et seulement si un lien fiable est trouvé.",
                         "en": "Your personalised advice will appear here after the analysis of your {total} "
                               "days of notes, and only if a reliable link is found."},
    "conseils_compte": {"fr": "{n} jour(s) de notes sur {total}", "en": "{n} day(s) of notes out of {total}"},
    "conseils_aucun_titre": {"fr": "Pas de conseil personnalisé", "en": "No personalised advice"},
    "conseils_aucun_texte": {"fr": "Aucun déclencheur fiable n'a été trouvé : aucun conseil personnalisé n'est "
                                   "proposé. Suivez le plan d'action établi avec votre médecin.",
                             "en": "No reliable trigger was found: no personalised advice is offered. Follow "
                                   "the action plan agreed with your doctor."},
    "conseils_constat": {"fr": "**Constat :** {constat}", "en": "**Finding:** {constat}"},
    "conseil_constat_texte": {"fr": "{sens} ({moment}).", "en": "{sens} ({moment})."},
    "conseil_detail": {"fr": "Lien mesuré ({moment}) : ρ = {rho}, p corrigée (Holm) = {p}, sur {n} jours.",
                       "en": "Link measured ({moment}): ρ = {rho}, corrected p (Holm) = {p}, over {n} days."},
    "conseil_contraire": {"fr": " Ce sens est contraire à celui habituellement décrit pour l'asthme.",
                          "en": " This direction is the opposite of the one usually described for asthma."},
    "conseil_pollution_plus": {
        "fr": "Consultez chaque jour la qualité de l'air. Quand les PM2.5 dépassent 15 µg/m³ (valeur guide de "
              "l'OMS), limitez les efforts dehors, surtout près des grands axes, et aérez votre logement aux "
              "heures les moins polluées.",
        "en": "Check the air quality every day. When PM2.5 exceeds 15 µg/m³ (WHO guideline), limit outdoor "
              "exertion, especially near busy roads, and air your home at the least polluted times.",
    },
    "conseil_pollution_moins": {
        "fr": "Votre gêne est plus forte les jours où les PM2.5 sont basses. Ce lien inhabituel ne justifie "
              "aucune mesure contre la pollution : regardez avec votre médecin ce qui accompagne ces "
              "jours-là (air plus froid, vent, pollens...).",
        "en": "Your symptoms are worse on days when PM2.5 is low. This unusual link does not justify any "
              "measure against pollution: look with your doctor at what comes with those days (colder "
              "air, wind, pollen...).",
    },
    "conseil_pollen_plus": {
        "fr": "Suivez les bulletins polliniques. Les jours chargés, gardez les fenêtres fermées aux heures de "
              "pic, rincez vos cheveux le soir et évitez de sécher le linge dehors.",
        "en": "Follow the pollen forecasts. On high days, keep windows closed at peak times, rinse your hair "
              "in the evening and avoid drying laundry outside.",
    },
    "conseil_pollen_moins": {
        "fr": "Votre gêne est plus forte les jours où il y a peu de pollen : le pollen ne semble pas en cause. "
              "Aucune mesure anti-pollen n'est suggérée ; parlez de ce constat à votre médecin.",
        "en": "Your symptoms are worse on days with little pollen: pollen does not seem to be the cause. No "
              "anti-pollen measure is suggested; talk to your doctor about this finding.",
    },
    "conseil_air_froid_moins": {
        "fr": "Par temps froid, couvrez votre nez et votre bouche (écharpe), respirez par le nez et commencez "
              "tout effort dehors par un échauffement progressif.",
        "en": "In cold weather, cover your nose and mouth (scarf), breathe through your nose and start any "
              "outdoor exertion with a gradual warm-up.",
    },
    "conseil_air_froid_plus": {
        "fr": "Votre gêne est plus forte quand il fait doux : l'air froid ne semble pas en cause. La douceur "
              "s'accompagne parfois de pollens ou de pollution ; parlez-en à votre médecin.",
        "en": "Your symptoms are worse when it is mild: cold air does not seem to be the cause. Mild weather "
              "sometimes comes with pollen or pollution; talk to your doctor about it.",
    },
    "conseil_humidite_plus": {
        "fr": "Les jours humides, aérez brièvement, gardez l'humidité intérieure entre 40 et 60 % (un "
              "hygromètre aide) et surveillez l'apparition de moisissures.",
        "en": "On humid days, air your home briefly, keep indoor humidity between 40 and 60 % (a hygrometer "
              "helps) and watch for mould.",
    },
    "conseil_humidite_moins": {
        "fr": "Votre gêne est plus forte quand l'air est sec. Évitez de surchauffer le logement, buvez "
              "régulièrement et demandez à votre médecin si un humidificateur est adapté.",
        "en": "Your symptoms are worse when the air is dry. Avoid overheating your home, drink regularly and "
              "ask your doctor whether a humidifier is suitable.",
    },
    "conseil_manque_sommeil_plus": {
        "fr": "Visez des horaires de sommeil réguliers. Attention : l'asthme lui-même peut écourter les nuits ; "
              "si des symptômes vous réveillent, signalez-le à votre médecin.",
        "en": "Aim for regular sleep times. Note: asthma itself can shorten your nights; if symptoms wake you "
              "up, tell your doctor.",
    },
    "conseil_manque_sommeil_moins": {
        "fr": "Votre gêne est plus forte après des nuits longues : rien n'indique qu'il faille dormir moins. "
              "Des nuits longues peuvent refléter une fatigue ou une infection ; parlez-en à votre médecin.",
        "en": "Your symptoms are worse after long nights: nothing suggests you should sleep less. Long nights "
              "can reflect tiredness or an infection; talk to your doctor about it.",
    },
    "conseil_sport_exterieur_plus": {
        "fr": "Avant une activité dehors, faites un échauffement progressif et demandez à votre médecin s'il "
              "faut adapter votre traitement à l'effort. Les jours défavorables, préférez une activité en "
              "intérieur.",
        "en": "Before outdoor activity, warm up gradually and ask your doctor whether your treatment should be "
              "adapted to exercise. On unfavourable days, prefer an indoor activity.",
    },
    "conseil_sport_exterieur_moins": {
        "fr": "Les jours actifs dehors sont associés à moins de gêne : rien n'indique qu'il faille réduire "
              "votre activité. Continuez à bouger, à votre rythme.",
        "en": "Active days outdoors are associated with fewer symptoms: nothing suggests you should reduce "
              "your activity. Keep moving, at your own pace.",
    },
    "conseil_uv_plus": {
        "fr": "Les jours de fort indice UV sont souvent chauds et riches en ozone : évitez les efforts dehors "
              "entre 12 h et 16 h.",
        "en": "Days with a high UV index are often hot and high in ozone: avoid outdoor exertion between "
              "12 pm and 4 pm.",
    },
    "conseil_uv_moins": {
        "fr": "Votre gêne est plus forte les jours où l'indice UV est bas (temps couvert, saison froide). Le "
              "soleil ne semble pas en cause ; parlez de ce constat à votre médecin.",
        "en": "Your symptoms are worse on days when the UV index is low (cloudy weather, cold season). The "
              "sun does not seem to be the cause; talk to your doctor about this finding.",
    },

    # ------------------------------------------------------------ suivi de l'IA
    "suivi_titre": {"fr": "Ce que fait l'IA", "en": "What the AI does"},
    "suivi_intro": {"fr": "Chaque étape est enregistrée ici, pour que vous puissiez vérifier ce qui se passe : "
                          "données reçues, tests effectués, corrections, décisions.",
                    "en": "Every step is recorded here, so you can check what happens: data received, "
                          "tests run, corrections, decisions."},
    "suivi_vide": {"fr": "Rien à afficher pour l'instant. Les étapes apparaîtront dès votre première journée "
                         "enregistrée.",
                   "en": "Nothing to show yet. Steps will appear as soon as you save your first day."},
    "suivi_filtre": {"fr": "Filtrer par étape", "en": "Filter by step"},
    "suivi_col_date": {"fr": "Date et heure", "en": "Date and time"},
    "suivi_col_etape": {"fr": "Étape", "en": "Step"},
    "suivi_col_message": {"fr": "Message", "en": "Message"},
    "suivi_col_details": {"fr": "Détails", "en": "Details"},
    "suivi_vider": {"fr": "Vider le suivi", "en": "Clear the log"},

    "etape_donnees": {"fr": "Données", "en": "Data"},
    "etape_analyse": {"fr": "Analyse", "en": "Analysis"},
    "etape_decision": {"fr": "Décision", "en": "Decision"},
    "etape_collecte": {"fr": "Collecte", "en": "Collection"},
    "etape_stockage": {"fr": "Stockage", "en": "Storage"},
    "etape_reglages": {"fr": "Réglages", "en": "Settings"},
    "etape_demo": {"fr": "Démo", "en": "Demo"},

    "trace_donnees_recues": {"fr": "Données reçues : {notes} notes, {journees} journées d'environnement",
                             "en": "Data received: {notes} notes, {journees} days of environmental data"},
    "trace_phase_debut": {"fr": "Phase de départ : encore {restantes} notes avant les pistes",
                          "en": "Start phase: {restantes} more notes before the leads"},
    "trace_test_spearman": {"fr": "Test de Spearman : {facteur} ({decalage})",
                            "en": "Spearman test: {facteur} ({decalage})"},
    "trace_test_non_realise": {"fr": "Test non réalisé : {facteur} ({decalage})",
                               "en": "Test not run: {facteur} ({decalage})"},
    "trace_holm": {"fr": "Correction de Holm sur la famille « {famille} » ({nombre} tests)",
                   "en": "Holm correction on the “{famille}” family ({nombre} tests)"},
    "trace_piste": {"fr": "Piste (confiance faible) : {facteur}", "en": "Lead (low confidence): {facteur}"},
    "trace_piste_impossible": {"fr": "Piste impossible : {facteur}", "en": "No lead possible: {facteur}"},
    "trace_retenus": {"fr": "Déclencheur(s) fiable(s) retenu(s)", "en": "Reliable trigger(s) retained"},
    "trace_aucun_retenu": {"fr": "Aucun déclencheur fiable", "en": "No reliable trigger"},
    "trace_appel_open_meteo": {"fr": "Appel Open-Meteo pour ({latitude}, {longitude})",
                               "en": "Open-Meteo call for ({latitude}, {longitude})"},
    "trace_echec_recuperation": {"fr": "Échec de la récupération", "en": "Retrieval failed"},
    "trace_env_recu": {"fr": "Données reçues : {nombre} journée(s)", "en": "Data received: {nombre} day(s)"},
    "trace_niveaux_du_jour": {"fr": "Niveaux du jour reçus pour ({latitude}, {longitude})",
                              "en": "Today's levels received for ({latitude}, {longitude})"},
    "trace_echec_verification": {"fr": "Échec de la vérification du lieu", "en": "Location check failed"},
    "trace_lieu_choisi": {"fr": "Lieu choisi : {lieu}", "en": "Location chosen: {lieu}"},
    "trace_soupcons_retires": {"fr": "Soupçon(s) retiré(s) : donnée indisponible pour ce lieu",
                               "en": "Suspicion(s) removed: data not available for this location"},
    "trace_premier_lancement": {"fr": "Premier lancement terminé", "en": "First launch completed"},
    "trace_soupcons_modifies": {"fr": "Soupçons modifiés", "en": "Suspicions changed"},
    "trace_note_enregistree": {"fr": "Note enregistrée pour le {date}", "en": "Note saved for {date}"},
    "trace_note_remplacee": {"fr": "Note remplacée pour le {date}", "en": "Note replaced for {date}"},
    "trace_demo_generee": {"fr": "Données fictives générées : {scenario}", "en": "Fictional data generated: {scenario}"},

    "raison_donnees_insuffisantes": {"fr": "données insuffisantes ou constantes",
                                     "en": "insufficient or constant data"},
    "raison_trop_peu_donnees": {"fr": "trop peu de données", "en": "too little data"},
    "critere_retenu": {"fr": "p corrigée < {seuil_p} et |ρ| ≥ {seuil_rho}",
                       "en": "corrected p < {seuil_p} and |ρ| ≥ {seuil_rho}"},
    "detail_lien": {"fr": "{facteur} ({decalage}) : ρ = {rho}, p Holm = {p} ; {sens}",
                    "en": "{facteur} ({decalage}): ρ = {rho}, Holm p = {p}; {sens}"},
    "detail_test": {"fr": "{facteur} ({decalage}) : {p}", "en": "{facteur} ({decalage}): {p}"},

    # Étiquettes des détails du suivi (une par nom de paramètre enregistré).
    "detail_activite": {"fr": "activité", "en": "activity"},
    "detail_appel_api": {"fr": "appel à l'API", "en": "API call"},
    "detail_critere": {"fr": "critère", "en": "criterion"},
    "detail_date_locale": {"fr": "date locale", "en": "local date"},
    "detail_decalage": {"fr": "moment", "en": "timing"},
    "detail_disponibilite": {"fr": "disponibilité", "en": "availability"},
    "detail_du": {"fr": "du", "en": "from"},
    "detail_au": {"fr": "au", "en": "to"},
    "detail_erreur": {"fr": "erreur", "en": "error"},
    "detail_gene": {"fr": "gêne", "en": "symptoms"},
    "detail_graine": {"fr": "graine", "en": "seed"},
    "detail_journees_environnement": {"fr": "journées d'environnement", "en": "environmental days"},
    "detail_jours_utiles": {"fr": "jours utiles", "en": "days needed"},
    "detail_lieu": {"fr": "lieu", "en": "location"},
    "detail_minimum": {"fr": "minimum", "en": "minimum"},
    "detail_n": {"fr": "n", "en": "n"},
    "detail_notes": {"fr": "notes", "en": "notes"},
    "detail_p_brute": {"fr": "p brute", "en": "raw p"},
    "detail_paires": {"fr": "paires", "en": "pairs"},
    "detail_phase": {"fr": "phase", "en": "phase"},
    "detail_provisoires": {"fr": "provisoires", "en": "provisional"},
    "detail_raison": {"fr": "raison", "en": "reason"},
    "detail_retenus": {"fr": "retenus", "en": "retained"},
    "detail_retires": {"fr": "retirés", "en": "removed"},
    "detail_rho": {"fr": "rho", "en": "rho"},
    "detail_sens": {"fr": "sens", "en": "direction"},
    "detail_sommeil": {"fr": "sommeil", "en": "sleep"},
    "detail_soupcons": {"fr": "soupçons", "en": "suspicions"},
    "detail_tests": {"fr": "p Holm", "en": "Holm p"},
    "detail_valeurs": {"fr": "valeurs", "en": "values"},
    "detail_valeurs_manquantes": {"fr": "valeurs manquantes", "en": "missing values"},

    # ------------------------------------------------------------ réglages
    "reglages_titre": {"fr": "Réglages", "en": "Settings"},
    "reglages_demo": {"fr": "Mode démo : les réglages concernent vos données personnelles. Choisissez "
                            "« Mes données » en haut à droite pour les modifier.",
                      "en": "Demo mode: settings apply to your personal data. Choose “My data” at the top "
                            "right to change them."},
    "reglages_lieu": {"fr": "Lieu", "en": "Location"},
    "reglages_lieu_actuel": {"fr": "Lieu actuel : **{lieu}** ({latitude}, {longitude})",
                             "en": "Current location: **{lieu}** ({latitude}, {longitude})"},
    "reglages_lieu_aide": {"fr": "Le lieu est enregistré avec chaque note : changer de lieu ne modifie pas "
                                 "les jours déjà notés.",
                           "en": "The location is saved with each note: changing it does not change the days "
                                 "already recorded."},
    "reglages_changer_lieu": {"fr": "Changer de lieu", "en": "Change location"},
    "reglages_soupcons": {"fr": "Soupçons", "en": "Suspicions"},
    "reglages_enregistrer_soupcons": {"fr": "Enregistrer les soupçons", "en": "Save suspicions"},
    "reglages_soupcons_fixes": {"fr": "Les soupçons sont fixés après la première note : les choisir après "
                                      "avoir vu les données fausserait l'analyse.",
                                "en": "Suspicions are locked after the first note: choosing them after seeing "
                                      "the data would bias the analysis."},
    "reglages_mes_donnees": {"fr": "Mes données", "en": "My data"},
    "reglages_cloud": {"fr": "Version en ligne : vos données ne vivent que dans cette session.",
                       "en": "Online version: your data only lives in this session."},
    "reglages_confirmer": {"fr": "Je veux effacer toutes mes données (journal, lieu, soupçons, suivi)",
                           "en": "I want to erase all my data (journal, location, suspicions, log)"},
    "reglages_effacer": {"fr": "Effacer mes données", "en": "Erase my data"},
}


# ---------------------------------------------------------------------------
# Langue active
# ---------------------------------------------------------------------------

def langue_courante() -> str:
    """Langue de la session Streamlit en cours ; la langue par défaut hors de Streamlit."""
    forcee = _langue_forcee.get()
    if forcee:
        return forcee
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        if get_script_run_ctx(suppress_warning=True) is None:
            return LANGUE_PAR_DEFAUT
        import streamlit as st
        langue = st.session_state.get(CLE_SESSION, LANGUE_PAR_DEFAUT)
    except Exception:   # Streamlit absent ou session indisponible
        return LANGUE_PAR_DEFAUT
    return langue if langue in LANGUES else LANGUE_PAR_DEFAUT


@contextmanager
def utiliser_langue(langue: str):
    """Force une langue le temps d'un bloc (tests, scripts)."""
    jeton = _langue_forcee.set(langue)
    try:
        yield
    finally:
        _langue_forcee.reset(jeton)


def existe(cle: str) -> bool:
    return cle in TRADUCTIONS


def t(cle: str, langue: str | None = None, **parametres) -> str:
    """Texte traduit de `cle`, avec les {paramètres} remplacés."""
    texte = TRADUCTIONS[cle][langue or langue_courante()]
    return texte.format(**parametres) if parametres else texte


# ---------------------------------------------------------------------------
# Formats : nombres et dates
# ---------------------------------------------------------------------------

def _virgule(texte: str, langue: str | None) -> str:
    return texte.replace(".", ",") if (langue or langue_courante()) == "fr" else texte


def nombre(valeur, chiffres: int = 1, langue: str | None = None) -> str:
    """Nombre avec `chiffres` décimales : 0,55 en français, 0.55 en anglais ; « — » si absent."""
    if valeur is None or (isinstance(valeur, float) and math.isnan(valeur)):
        return "—"
    return _virgule(f"{float(valeur):.{chiffres}f}", langue)


def nombre_court(valeur, langue: str | None = None) -> str:
    """Nombre sans zéros inutiles (15, 0,05, 0,0089)."""
    if valeur is None or (isinstance(valeur, float) and math.isnan(valeur)):
        return "—"
    if isinstance(valeur, int) and not isinstance(valeur, bool):
        return str(valeur)
    return _virgule(f"{float(valeur):g}", langue)


def _en_date(jour) -> date:
    if isinstance(jour, datetime):
        return jour.date()
    if isinstance(jour, date):
        return jour
    return date.fromisoformat(str(jour)[:10])


def date_affichee(jour, langue: str | None = None) -> str:
    """23/12/2026 en français, Dec 23, 2026 en anglais."""
    jour = _en_date(jour)
    langue = langue or langue_courante()
    if langue == "en":
        return f"{t(f'mois_{jour.month}', 'en')} {jour.day}, {jour.year}"
    return f"{jour:%d/%m/%Y}"


def date_heure_affichee(horodatage, langue: str | None = None) -> str:
    """Date et heure d'un horodatage ISO (23/12/2026 14:05 ou Dec 23, 2026 14:05)."""
    try:
        moment = horodatage if isinstance(horodatage, datetime) else datetime.fromisoformat(str(horodatage))
    except ValueError:
        return str(horodatage)
    return f"{date_affichee(moment, langue)} {moment:%H:%M}"
