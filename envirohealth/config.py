"""Constantes de l'application : facteurs étudiés, seuils, paramètres statistiques, modes."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# ---------------------------------------------------------------------------
# Chemins et modes d'exécution
# ---------------------------------------------------------------------------

DOSSIER_DONNEES = Path(__file__).resolve().parent.parent / "donnees"
CHEMIN_BASE = DOSSIER_DONNEES / "envirohealth.db"

# Modes possibles (variable d'environnement ENVIROHEALTH_MODE) :
#   "local" : une base SQLite sur le disque (usage personnel, par défaut) ;
#   "cloud" : une base en mémoire par session (Streamlit Community Cloud) ;
#   "demo"  : seul le mode démo est proposé (vitrine en ligne).
MODES_APPLICATION = ("local", "cloud", "demo")


def mode_application() -> str:
    """Lit le mode d'exécution ; toute valeur inconnue revient au mode local."""
    mode = os.environ.get("ENVIROHEALTH_MODE", "local").strip().lower()
    return mode if mode in MODES_APPLICATION else "local"


# ---------------------------------------------------------------------------
# Paramètres de l'analyse
# ---------------------------------------------------------------------------

SOUPCONS_MAX = 3
NOTES_POUR_PISTES = 10      # à partir de 10 notes : pistes (confiance faible)
NOTES_POUR_ANALYSE = 30     # à partir de 30 notes : analyse statistique
PAIRES_MIN_PISTE = 8        # paires de valeurs minimales pour calculer une piste
PAIRES_MIN_TEST = 30        # paires minimales pour qu'un test soit réalisé
SEUIL_P = 0.05              # p corrigée (Holm) maximale
SEUIL_RHO = 0.3             # |rho| minimal pour retenir un lien
SEUIL_RHO_PISTE = 0.2       # en dessous : « pas de tendance nette »

DECALAGES = {"j0": "le jour même", "j1": "la veille"}

# ---------------------------------------------------------------------------
# Réponses du journal et leur codage numérique
# ---------------------------------------------------------------------------

GENE = {"aucune": 0, "legere": 1, "moyenne": 2, "forte": 3}
GENE_LIBELLES = {"aucune": "Aucune", "legere": "Légère", "moyenne": "Moyenne", "forte": "Forte"}

# Score de « manque de sommeil » : plus il est haut, moins la personne a dormi.
SOMMEIL = {"moins_6": 2, "6_8": 1, "plus_8": 0}
SOMMEIL_LIBELLES = {"moins_6": "Moins de 6 h", "6_8": "6 à 8 h", "plus_8": "Plus de 8 h"}

# Score d'activité en extérieur : plus il est haut, plus l'effort a été intense.
ACTIVITE = {"aucune": 0, "marche": 1, "sport": 2}
ACTIVITE_LIBELLES = {"aucune": "Aucune", "marche": "Marche", "sport": "Sport"}


# ---------------------------------------------------------------------------
# Facteurs étudiés
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Facteur:
    """Un facteur testé statistiquement."""

    cle: str
    libelle: str
    colonne: str              # colonne du tableau d'analyse
    source: str               # "environnement" ou "journal"
    selectionnable: bool      # peut être choisi comme soupçon
    sens_attendu: int | None  # +1 : la gêne monte avec la variable ; -1 : l'inverse
    quand_haut: str           # fin de phrase quand la variable est haute
    quand_bas: str            # fin de phrase quand la variable est basse
    disponibilite: str | None = None  # variable à vérifier pour le lieu


FACTEURS: dict[str, Facteur] = {
    # Seules les PM2.5 sont testées pour la pollution (PM10 est seulement affiché).
    "pollution": Facteur(
        "pollution", "Pollution (PM2.5)", "pm25", "environnement", True, +1,
        "les particules fines PM2.5 sont élevées", "les particules fines PM2.5 sont basses",
        "pm25",
    ),
    "pollen": Facteur(
        "pollen", "Pollen", "pollen", "environnement", True, +1,
        "il y a beaucoup de pollen", "il y a peu de pollen", "pollen",
    ),
    # Air froid : on teste la température minimale ; le lien attendu est négatif.
    "air_froid": Facteur(
        "air_froid", "Air froid (température minimale)", "temp_min", "environnement", True, -1,
        "il fait plus doux", "il fait plus froid", "temperature",
    ),
    "humidite": Facteur(
        "humidite", "Humidité", "humidite", "environnement", True, +1,
        "l'air est humide", "l'air est sec", "humidite",
    ),
    "manque_sommeil": Facteur(
        "manque_sommeil", "Manque de sommeil", "manque_sommeil", "journal", True, +1,
        "vous avez peu dormi", "vous avez bien dormi",
    ),
    "sport_exterieur": Facteur(
        "sport_exterieur", "Sport en extérieur", "activite", "journal", True, +1,
        "vous avez eu une activité physique en extérieur",
        "vous n'avez pas eu d'activité physique en extérieur",
    ),
    # Facteur connu de l'asthme, testé mais non proposé comme soupçon.
    "uv": Facteur(
        "uv", "Indice UV", "uv", "environnement", False, None,
        "l'indice UV est élevé", "l'indice UV est bas", "uv",
    ),
}

SOUPCONS_POSSIBLES = [cle for cle, f in FACTEURS.items() if f.selectionnable]


# ---------------------------------------------------------------------------
# Seuils affichés dans la vue « niveaux du jour »
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Seuil:
    """Seuil de référence d'une variable d'environnement."""

    colonne: str
    libelle: str
    unite: str
    source: str              # "OMS" ou "Repère"
    haut: float | None       # au-dessus : niveau défavorable
    bas: float | None = None  # en dessous : niveau défavorable
    note: str = ""
    haut_inclus: bool = False  # True : le seuil haut lui-même est déjà défavorable (UV ≥ 6)


SEUILS: dict[str, Seuil] = {
    "pm25": Seuil("pm25", "Particules fines PM2.5", "µg/m³", "OMS", 15.0,
                  note="Valeur guide OMS 2021, moyenne sur 24 h"),
    "pm10": Seuil("pm10", "Particules PM10", "µg/m³", "OMS", 45.0,
                  note="Valeur guide OMS 2021, moyenne sur 24 h (affiché, non testé)"),
    "pollen": Seuil("pollen", "Pollen (total)", "grains/m³", "Repère", 50.0,
                    note="Pas de seuil OMS ; repère d'allergologie"),
    "temp_min": Seuil("temp_min", "Température minimale", "°C", "Repère", None, 10.0,
                      note="Pas de seuil OMS ; air froid en dessous de 10 °C"),
    "humidite": Seuil("humidite", "Humidité relative", "%", "Repère", 70.0, 30.0,
                      note="Pas de seuil OMS ; zone confortable 30-70 %"),
    "uv": Seuil("uv", "Indice UV (max)", "", "OMS", 6.0,
                note="Échelle OMS : élevé à partir de 6", haut_inclus=True),
}

# Lien entre une colonne affichée et le soupçon correspondant.
COLONNE_VERS_SOUPCON = {
    "pm25": "pollution", "pm10": "pollution", "pollen": "pollen",
    "temp_min": "air_froid", "humidite": "humidite", "uv": "uv",
}

# Échelle OMS de l'indice UV : (borne basse incluse, libellé).
ECHELLE_UV = [(11, "Extrême"), (8, "Très élevé"), (6, "Élevé"), (3, "Modéré"), (0, "Faible")]

AVERTISSEMENT_MEDICAL = (
    "EnviroHealth Analyst ne remplace pas un avis médical. Les liens trouvés sont "
    "statistiques et ne prouvent pas une cause. Ne modifiez jamais votre traitement "
    "sans en parler à votre médecin. En cas de crise grave, appelez les urgences."
)
