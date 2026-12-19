"""Accès à la base SQLite : profil, journal, environnement et suivi de l'IA.

La base peut être un fichier (usage local) ou ":memory:" (une base par session
sur Streamlit Community Cloud, ou pour le mode démo).
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

from ..lieu import Lieu, arrondir

SCHEMA = """
CREATE TABLE IF NOT EXISTS profil (
    cle     TEXT PRIMARY KEY,
    valeur  TEXT NOT NULL            -- valeur encodée en JSON
);

CREATE TABLE IF NOT EXISTS journal (
    date        TEXT PRIMARY KEY,    -- AAAA-MM-JJ
    gene        TEXT NOT NULL,       -- aucune / legere / moyenne / forte
    sommeil     TEXT NOT NULL,       -- moins_6 / 6_8 / plus_8
    activite    TEXT NOT NULL,       -- aucune / marche / sport
    lieu_nom    TEXT NOT NULL,
    lieu_region TEXT,
    lieu_pays   TEXT,
    latitude    REAL NOT NULL,       -- arrondie à 2 décimales
    longitude   REAL NOT NULL,
    cree_le     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS environnement (
    date        TEXT NOT NULL,
    latitude    REAL NOT NULL,
    longitude   REAL NOT NULL,
    pm25        REAL,
    pm10        REAL,
    pollen      REAL,
    temp_min    REAL,
    temp_moy    REAL,
    temp_max    REAL,
    humidite    REAL,
    uv          REAL,
    provisoire  INTEGER NOT NULL DEFAULT 0,  -- 1 si la journée n'était pas finie
    recupere_le TEXT NOT NULL,
    PRIMARY KEY (date, latitude, longitude)
);

CREATE TABLE IF NOT EXISTS trace_ia (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    horodatage  TEXT NOT NULL,
    etape       TEXT NOT NULL,
    message     TEXT NOT NULL,
    details     TEXT                 -- JSON facultatif
);
"""

COLONNES_ENVIRONNEMENT = ["pm25", "pm10", "pollen", "temp_min", "temp_moy", "temp_max", "humidite", "uv"]


def _maintenant() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _nombre_ou_none(valeur):
    """Convertit NaN en None pour SQLite."""
    if valeur is None:
        return None
    try:
        if pd.isna(valeur):
            return None
    except (TypeError, ValueError):
        pass
    return float(valeur)


class Base:
    """Petite couche d'accès à SQLite."""

    def __init__(self, chemin: str | Path = ":memory:") -> None:
        if str(chemin) != ":memory:":
            Path(chemin).parent.mkdir(parents=True, exist_ok=True)
        # check_same_thread=False : Streamlit peut relancer le script dans un autre fil.
        self.connexion = sqlite3.connect(str(chemin), check_same_thread=False)
        self.connexion.row_factory = sqlite3.Row
        self.connexion.executescript(SCHEMA)
        self._migrer()
        self.connexion.commit()

    def _migrer(self) -> None:
        """Ajoute aux bases créées avant une mise à jour les colonnes qui leur manquent."""
        existantes = {l["name"] for l in self.connexion.execute("PRAGMA table_info(environnement)")}
        for colonne in COLONNES_ENVIRONNEMENT:
            if colonne not in existantes:
                self.connexion.execute(f"ALTER TABLE environnement ADD COLUMN {colonne} REAL")

    # ------------------------------------------------------------------ profil
    def lire_profil(self, cle: str, defaut=None):
        ligne = self.connexion.execute("SELECT valeur FROM profil WHERE cle = ?", (cle,)).fetchone()
        return json.loads(ligne["valeur"]) if ligne else defaut

    def ecrire_profil(self, cle: str, valeur) -> None:
        self.connexion.execute(
            "INSERT INTO profil (cle, valeur) VALUES (?, ?) "
            "ON CONFLICT(cle) DO UPDATE SET valeur = excluded.valeur",
            (cle, json.dumps(valeur, ensure_ascii=False)),
        )
        self.connexion.commit()

    def lieu_actuel(self) -> Lieu | None:
        return Lieu.depuis_dict(self.lire_profil("lieu"))

    # ----------------------------------------------------------------- journal
    def enregistrer_journal(self, jour: str, gene: str, sommeil: str, activite: str, lieu: Lieu) -> bool:
        """Enregistre (ou remplace) la note d'un jour. Renvoie True si elle remplace une note."""
        existait = self.connexion.execute(
            "SELECT 1 FROM journal WHERE date = ?", (jour,)
        ).fetchone() is not None
        self.connexion.execute(
            "INSERT OR REPLACE INTO journal (date, gene, sommeil, activite, lieu_nom, lieu_region, "
            "lieu_pays, latitude, longitude, cree_le) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (jour, gene, sommeil, activite, lieu.nom, lieu.region, lieu.pays,
             arrondir(lieu.latitude), arrondir(lieu.longitude), _maintenant()),
        )
        self.connexion.commit()
        return existait

    def lire_journal(self) -> pd.DataFrame:
        return pd.read_sql_query("SELECT * FROM journal ORDER BY date", self.connexion)

    def nombre_notes(self) -> int:
        return self.connexion.execute("SELECT COUNT(*) FROM journal").fetchone()[0]

    # ------------------------------------------------------------ environnement
    def enregistrer_environnement(self, lignes: pd.DataFrame) -> int:
        """Insère ou met à jour des journées d'environnement.

        `lignes` contient : date, latitude, longitude, provisoire et les colonnes mesurées.
        """
        moment = _maintenant()
        for _, ligne in lignes.iterrows():
            self.connexion.execute(
                "INSERT OR REPLACE INTO environnement (date, latitude, longitude, "
                + ", ".join(COLONNES_ENVIRONNEMENT)
                + ", provisoire, recupere_le) VALUES ("
                + ", ".join("?" * (len(COLONNES_ENVIRONNEMENT) + 5)) + ")",
                (
                    str(ligne["date"]), arrondir(ligne["latitude"]), arrondir(ligne["longitude"]),
                    *[_nombre_ou_none(ligne.get(c)) for c in COLONNES_ENVIRONNEMENT],
                    int(bool(ligne.get("provisoire", 0))), moment,
                ),
            )
        self.connexion.commit()
        return len(lignes)

    def lire_environnement(self) -> pd.DataFrame:
        return pd.read_sql_query(
            "SELECT * FROM environnement ORDER BY date, latitude, longitude", self.connexion
        )

    def environnement_recent(self, latitude: float, longitude: float, jusqu_au: str) -> dict | None:
        """Dernière journée enregistrée pour un lieu, au plus tard à la date donnée."""
        ligne = self.connexion.execute(
            "SELECT * FROM environnement WHERE latitude = ? AND longitude = ? AND date <= ? "
            "ORDER BY date DESC LIMIT 1",
            (arrondir(latitude), arrondir(longitude), jusqu_au),
        ).fetchone()
        return dict(ligne) if ligne else None

    def cles_environnement(self, provisoire: bool = False) -> set[tuple[str, float, float]]:
        """Journées connues : définitives (par défaut) ou provisoires."""
        lignes = self.connexion.execute(
            "SELECT date, latitude, longitude FROM environnement WHERE provisoire = ?",
            (int(provisoire),),
        ).fetchall()
        return {(l["date"], l["latitude"], l["longitude"]) for l in lignes}

    def cles_environnement_definitives(self) -> set[tuple[str, float, float]]:
        return self.cles_environnement(provisoire=False)

    # ---------------------------------------------------------------- trace IA
    def ajouter_trace(self, etape: str, message: str, details: dict | None = None) -> None:
        self.connexion.execute(
            "INSERT INTO trace_ia (horodatage, etape, message, details) VALUES (?, ?, ?, ?)",
            (_maintenant(), etape, message,
             json.dumps(details, ensure_ascii=False, default=str) if details else None),
        )
        self.connexion.commit()

    def lire_trace(self) -> pd.DataFrame:
        return pd.read_sql_query("SELECT * FROM trace_ia ORDER BY id DESC", self.connexion)

    def vider_trace(self) -> None:
        self.connexion.execute("DELETE FROM trace_ia")
        self.connexion.commit()

    # ------------------------------------------------------------- entretien
    def tout_effacer(self) -> None:
        """Efface toutes les données (profil, journal, environnement, trace)."""
        for table in ("profil", "journal", "environnement", "trace_ia"):
            self.connexion.execute(f"DELETE FROM {table}")
        self.connexion.commit()

    def fermer(self) -> None:
        self.connexion.close()
