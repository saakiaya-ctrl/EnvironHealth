"""Constantes de l'application : facteurs étudiés, seuils, paramètres statistiques, modes."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .langues import t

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

# Décalages testés : "j0" (le jour même) et "j1" (la veille). Libellés : t("decalage_j0")…
DECALAGES = ("j0", "j1")

# ---------------------------------------------------------------------------
# Réponses du journal et leur codage numérique
# (la base ne garde que les codes ; libellés : t("gene_forte"), t("sommeil_6_8")…)
# ---------------------------------------------------------------------------

GENE = {"aucune": 0, "legere": 1, "moyenne": 2, "forte": 3}

# Score de « manque de sommeil » : plus il est haut, moins la personne a dormi.
SOMMEIL = {"moins_6": 2, "6_8": 1, "plus_8": 0}

# Score d'activité en extérieur : plus il est haut, plus l'effort a été intense.
ACTIVITE = {"aucune": 0, "marche": 1, "sport": 2}


# ---------------------------------------------------------------------------
# Facteurs étudiés
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Facteur:
    """Un facteur testé statistiquement."""

    cle: str
    colonne: str              # colonne du tableau d'analyse
    source: str               # "environnement" ou "journal"
    selectionnable: bool      # peut être choisi comme soupçon
    sens_attendu: int | None  # +1 : la gêne monte avec la variable ; -1 : l'inverse
    disponibilite: str | None = None  # variable à vérifier pour le lieu

    @property
    def libelle(self) -> str:
        return t(f"facteur_{self.cle}")

    @property
    def quand_haut(self) -> str:
        """Fin de phrase quand la variable est haute."""
        return t(f"facteur_{self.cle}_haut")

    @property
    def quand_bas(self) -> str:
        """Fin de phrase quand la variable est basse."""
        return t(f"facteur_{self.cle}_bas")


FACTEURS: dict[str, Facteur] = {
    # Seules les PM2.5 sont testées pour la pollution (PM10 est seulement affiché).
    "pollution": Facteur("pollution", "pm25", "environnement", True, +1, "pm25"),
    "pollen": Facteur("pollen", "pollen", "environnement", True, +1, "pollen"),
    # Air froid : on teste la température minimale ; le lien attendu est négatif.
    "air_froid": Facteur("air_froid", "temp_min", "environnement", True, -1, "temperature"),
    "humidite": Facteur("humidite", "humidite", "environnement", True, +1, "humidite"),
    "manque_sommeil": Facteur("manque_sommeil", "manque_sommeil", "journal", True, +1),
    "sport_exterieur": Facteur("sport_exterieur", "activite", "journal", True, +1),
    # Facteur connu de l'asthme, testé mais non proposé comme soupçon.
    "uv": Facteur("uv", "uv", "environnement", False, None, "uv"),
}

SOUPCONS_POSSIBLES = [cle for cle, f in FACTEURS.items() if f.selectionnable]


# ---------------------------------------------------------------------------
# Seuils affichés dans la vue « niveaux du jour »
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Seuil:
    """Seuil de référence d'une variable d'environnement."""

    colonne: str
    unite: str
    source: str              # "oms" ou "repere"
    haut: float | None       # au-dessus : niveau défavorable
    bas: float | None = None  # en dessous : niveau défavorable
    haut_inclus: bool = False  # True : le seuil haut lui-même est déjà défavorable (UV ≥ 6)

    @property
    def libelle(self) -> str:
        return t(f"seuil_{self.colonne}")

    @property
    def note(self) -> str:
        return t(f"seuil_{self.colonne}_note")

    @property
    def libelle_source(self) -> str:
        return t(f"source_{self.source}")


SEUILS: dict[str, Seuil] = {
    "pm25": Seuil("pm25", "µg/m³", "oms", 15.0),          # valeur guide OMS 2021, 24 h
    "pm10": Seuil("pm10", "µg/m³", "oms", 45.0),          # affiché, non testé
    "pollen": Seuil("pollen", "grains/m³", "repere", 50.0),
    "temp_min": Seuil("temp_min", "°C", "repere", None, 10.0),
    "humidite": Seuil("humidite", "%", "repere", 70.0, 30.0),
    "uv": Seuil("uv", "", "oms", 6.0, haut_inclus=True),  # échelle OMS : élevé dès 6
}

# Lien entre une colonne affichée et le soupçon correspondant.
COLONNE_VERS_SOUPCON = {
    "pm25": "pollution", "pm10": "pollution", "pollen": "pollen",
    "temp_min": "air_froid", "humidite": "humidite", "uv": "uv",
}

# Échelle OMS de l'indice UV : (borne basse incluse, code ; libellé : t("uv_<code>")).
ECHELLE_UV = [(11, "extreme"), (8, "tres_eleve"), (6, "eleve"), (3, "modere"), (0, "faible")]
