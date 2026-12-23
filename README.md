# EnviroHealth Analyst


EnviroHealth Analyst is a Python web app (Streamlit) that helps people with asthma find out
what triggers their symptoms. Every evening, you record your breathing discomfort, sleep and
outdoor activity in about 20 seconds; the app adds the air quality, pollen and weather of your
town from the free [Open-Meteo](https://open-meteo.com/) API. After 30 days, Spearman
correlations with a Holm correction look for the factors that are really linked to your
symptoms. Advice is only given for links found in your own data, and the app refuses to
conclude when the evidence is not there. Every step is shown in the “AI log” tab, and a demo
mode with fictional data lets you try it without typing anything.

The interface opens in **English** by default; the **FR | EN** selector at the top right
switches to French at any time, and the choice is remembered. It does not replace medical advice.

![Evening journal](captures/05_journal_saisie.png)

## Version française

Application web qui aide les personnes atteintes d'une maladie chronique à découvrir ce qui
déclenche leurs symptômes. Cette version est consacrée à l'**asthme** : pollution, pollen, air
froid, humidité, manque de sommeil, sport en extérieur. L'interface s'affiche en **anglais** par
défaut ; le sélecteur « FR | EN » en haut à droite permet de passer en **français** à tout moment.

## Le problème

Les personnes atteintes d'une maladie chronique soupçonnent souvent que la pollution, la chaleur
ou les UV aggravent leurs symptômes, mais c'est difficile à prouver de mémoire.

## Comment ça marche

1. **Chaque soir (20 secondes)** : on note l'intensité de la gêne, le sommeil et l'activité en extérieur.
2. **Environnement ajouté automatiquement** : qualité de l'air, pollen, température, humidité et UV
   de sa ville, grâce à l'API gratuite [Open-Meteo](https://open-meteo.com/).
3. **Après 30 jours** : des méthodes statistiques écrites en Python (corrélation de Spearman,
   correction de Holm) cherchent les facteurs vraiment liés aux symptômes.
4. **Conseils personnalisés** : par exemple, limiter le sport en extérieur un jour de forte pollution,
   uniquement si ce lien a été trouvé dans vos propres données.
5. **Honnête par conception** : avec moins de 30 jours de données, ou sans lien fiable, l'application
   refuse de conclure au lieu d'inventer un résultat.
6. **Onglet de transparence** : chaque étape de l'analyse est visible (« Suivi de l'IA »).

## Pourquoi un assistant IA généraliste ne suffit pas

Un assistant généraliste ne connaît ni vos données personnelles ni la qualité de l'air de votre
ville. EnviroHealth Analyst utilise vos propres informations pour répondre à une question précise :
*qu'est-ce qui déclenche mes symptômes ?*

## Avertissement médical

L'application ne pose **aucun diagnostic** et ne recommande **aucun médicament**. Elle ne remplace
pas un professionnel de santé. Les liens trouvés sont statistiques et ne prouvent pas une cause :
ne modifiez jamais votre traitement sans votre médecin.

## Installation et lancement

Il faut Python 3.10 ou plus récent.

```bash
git clone https://github.com/saakiaya-ctrl/EnvironHealth.git
cd EnvironHealth
python -m venv .venv
# Windows : .venv\Scripts\activate      macOS / Linux : source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

L'application s'ouvre dans le navigateur (http://localhost:8501). Vos données restent sur votre
ordinateur, dans `donnees/envirohealth.db` (SQLite). Ce dossier est exclu du dépôt Git.

## Données de démonstration

Pour essayer sans rien saisir, choisissez **Mode démo** en haut à droite. Ce mode propose deux
scénarios de 30 jours **fictifs** (un déclencheur trouvé, aucun lien), générés sans appel à
Internet, et ne touche pas à vos vraies données. Aucune donnée de santé réelle n'est stockée
dans ce dépôt.

## Lancer les tests

```bash
pip install pytest
python -m pytest tests
```

## Fonctionnement

1. **Premier lancement** : recherche de la ville, avec plusieurs résultats (nom, région, pays),
   ou bouton « Utiliser ma position ». L'application vérifie ensuite quelles variables existent
   pour ce lieu : le pollen n'est fourni par Open-Meteo qu'en Europe, et un lieu sans pollen ne
   le propose pas comme soupçon. Vous choisissez ensuite jusqu'à 3 soupçons.
2. **Journal du soir** : gêne (aucune, légère, moyenne, forte), sommeil (<6 h, 6-8 h, >8 h),
   activité en extérieur (aucune, marche, sport). Le lieu (coordonnées arrondies à 2 décimales,
   environ 1 km) est enregistré avec chaque note.
3. **Collecte** : pour chaque jour noté et pour sa veille, même non notée, l'application
   récupère auprès d'Open-Meteo (API gratuite, sans clé) les PM2.5, PM10, pollens, température,
   humidité et indice UV, au lieu où vous étiez ce jour-là. Elle utilise `timezone=auto` pour
   que les journées suivent l'heure locale, `past_days` pour les jours récents et des dates de
   début et de fin au-delà de 92 jours.
4. **Mes déclencheurs** :
   - **moins de 10 notes** : vos soupçons et les niveaux du jour, comparés aux valeurs guides de
     l'OMS (PM2.5, PM10, UV) ou à des repères (pollen, froid, humidité), avec un compteur ;
   - **10 à 29 notes** : des pistes sur vos soupçons seulement (sens du lien, badge
     « confiance faible ») ;
   - **30 notes et plus** (pas forcément consécutives) : une corrélation de Spearman entre chaque
     facteur et la gêne, le jour même et la veille. Les soupçons sont testés d'abord, puis les
     autres facteurs, avec une correction de Holm par famille. Un lien est retenu si
     p corrigée < 0,05 et |ρ| ≥ 0,3. Sinon, l'application affiche « aucun déclencheur fiable ».
     Pour la pollution, seules les PM2.5 sont testées ; les PM10 sont seulement affichées.
5. **Mes conseils** : ils sont produits uniquement à partir des liens retenus et suivent le sens
   réel observé, même s'il est contraire à celui attendu. Un conseil ne contredit jamais le lien.
6. **Suivi de l'IA** : journal de chaque étape (appels à l'API, données reçues, tests, p-valeurs
   brutes et corrigées, décision).
7. **Réglages** : changement de lieu à tout moment et effacement des données. Les soupçons sont
   fixés après la première note, car les choisir après avoir vu les données fausserait l'analyse.
8. **Langues** : l'application s'affiche en anglais au premier lancement (y compris en mode démo
   et dans la version en ligne). Le sélecteur « FR | EN » en haut à droite change toute
   l'interface immédiatement ; le choix est enregistré dans le profil et retrouvé au prochain
   lancement. Un profil créé quand l'application n'existait qu'en français garde le français. La base ne contient que des codes
   (`forte`, `j1`, `trace_test_spearman`…), traduits à l'affichage : les anciennes journées et le
   Suivi de l'IA s'affichent dans la langue choisie. Les dates (23/12/2026 ou Dec 23, 2026), les
   nombres (0,55 ou 0.55) et les noms de villes (paramètre `language` du géocodage) suivent aussi
   la langue.

## Organisation du code

```
app.py                      Point d'entrée Streamlit
.streamlit/config.toml      Couleurs du thème
captures/                   Captures d'écran de l'application
envirohealth/
  config.py                 Facteurs, seuils, paramètres statistiques, modes
  langues.py                Traductions français / anglais, t("cle"), formats des dates et nombres
  lieu.py                   Lieu (nom, région, pays, coordonnées arrondies)
  stockage/base.py          SQLite : profil, journal, environnement, trace_ia
  collecte/geocodage.py     Recherche de ville (géocodage Open-Meteo)
  collecte/open_meteo.py    Qualité de l'air + météo, moyennes journalières, disponibilité
  collecte/synchronisation.py  Récupère l'environnement manquant de chaque jour noté et de sa veille
  analyse/preparation.py    Tableau jour même / veille, au bon lieu
  analyse/statistiques.py   Spearman, correction de Holm
  analyse/phases.py         Phases (départ, pistes, analyse), tests, décision
  analyse/niveaux.py        Comparaison aux seuils OMS / repères
  analyse/conseils.py       Conseils selon le facteur et le sens du lien
  analyse/trace.py          Suivi de l'IA
  demo/generateur.py        Données fictives (2 scénarios, graine fixe)
  interface/                Pages Streamlit (accueil, journal, déclencheurs, conseils, suivi, réglages)
  interface/style.py        Apparence : polices, cartes, pastilles, calendrier
tests/                      Tests pytest
```

## Déploiement sur Streamlit Community Cloud

Sur Streamlit Community Cloud, le disque est partagé entre tous les visiteurs et effacé à chaque
redémarrage. Une base SQLite commune mélangerait donc les données de tout le monde. Le mode se
choisit avec la variable `ENVIROHEALTH_MODE`, à définir dans les *Secrets* de l'application
(les clés de premier niveau des secrets sont exposées comme variables d'environnement) :

```toml
# Paramètres de l'app > Secrets
ENVIROHEALTH_MODE = "cloud"   # ou "demo"
```

| Mode | Comportement |
|---|---|
| `local` (par défaut) | Base SQLite sur le disque (`donnees/envirohealth.db`) |
| `cloud` | Une base en mémoire **par session** (`st.session_state`) : aucun visiteur ne voit les données d'un autre, et tout est perdu à la fermeture de l'onglet |
| `demo` | Seul le mode démo est proposé (vitrine sans donnée personnelle) |

Étapes : poussez le dépôt sur GitHub, créez l'application sur share.streamlit.io avec `app.py`
comme fichier principal, puis ajoutez le secret ci-dessus.

## Limites

- **30 jours, c'est peu.** Avec 30 notes, seul un lien fort (|ρ| d'environ 0,5 ou plus) passe la
  correction de Holm. Un déclencheur réel mais modéré peut rester invisible : « aucun déclencheur
  fiable » ne veut pas dire « aucun déclencheur ». Plus on note de jours, plus l'analyse est sensible.
- **Les jours ne sont pas indépendants.** Le test de Spearman suppose des observations
  indépendantes. Or la pollution, la température ou la gêne d'un jour ressemblent à celles de la
  veille (autocorrélation), et les deux séries suivent souvent les saisons. Les p-valeurs sont
  alors trop optimistes et le risque de faux positif est plus élevé qu'annoncé. Pour la même
  raison, les tests « jour même » et « veille » d'un facteur sont très liés entre eux.
- **Corrélation n'est pas causalité.** Deux facteurs qui varient ensemble (par exemple froid et
  pollution en hiver) peuvent se masquer ou s'attribuer l'effet de l'autre. Le sens peut aussi
  être inversé : une nuit courte peut être la conséquence de l'asthme plutôt que sa cause.
- **Exposition estimée, pas mesurée.** Les données Open-Meteo sont modélisées (CAMS) sur une
  grille de plusieurs kilomètres. Elles ne reflètent ni l'air intérieur, ni les déplacements dans
  la journée.
- **Pollen** disponible seulement en Europe (modèle CAMS Europe).
- **Journée en cours** : la note du soir utilise une journée encore incomplète (mesures et
  prévisions). Elle est récupérée à nouveau le lendemain pour être complétée.
- **Seuils** : seules les PM2.5, PM10 et l'indice UV ont des valeurs guides de l'OMS. Les repères
  utilisés pour le pollen, le froid et l'humidité sont indicatifs.
- **Sommeil et activité de la veille** : ils ne sont connus que si la veille a été notée. Ces
  tests demandent donc des notes consécutives.

## Construit avec

- Python, Streamlit, pandas, SciPy
- API Open-Meteo (qualité de l'air, pollen, météo, UV, géocodage)

## Équipe

- saaki aya
- hiba chemchame

Créé pour GenHacks 2026. Licence MIT (voir [LICENSE](LICENSE)).
