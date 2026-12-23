"""Langues : chaque clé existe en français ET en anglais, et la base ne contient que des codes."""

import re
import string
import sys
from pathlib import Path

import pytest
import requests

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from envirohealth import config  # noqa: E402
from envirohealth.analyse.phases import analyser  # noqa: E402
from envirohealth.analyse.trace import Trace  # noqa: E402
from envirohealth.demo import SCENARIOS, generer_demo  # noqa: E402
from envirohealth.demo.generateur import LIEU_DEMO  # noqa: E402
from envirohealth.interface.composants import VARIABLES  # noqa: E402
from envirohealth.interface.suivi_ia import ligne_lisible  # noqa: E402
from envirohealth.interface.etat import langue_du_profil  # noqa: E402
from envirohealth.langues import (  # noqa: E402
    LANGUE_PAR_DEFAUT, LANGUES, TRADUCTIONS, langue_courante, date_affichee, date_heure_affichee, existe, nombre, nombre_court, t,
    utiliser_langue,
)
from envirohealth.stockage import Base  # noqa: E402


@pytest.fixture(autouse=True)
def interdire_le_reseau(monkeypatch):
    def refuser(*args, **kwargs):
        raise AssertionError("Appel réseau interdit dans les tests de langue")
    monkeypatch.setattr(requests, "get", refuser)


def _champs(texte: str) -> set[str]:
    return {nom for _, nom, _, _ in string.Formatter().parse(texte) if nom}


# ------------------------------------------------------------ dictionnaire
def test_chaque_cle_existe_dans_les_deux_langues():
    for cle, textes in TRADUCTIONS.items():
        assert set(textes) == set(LANGUES), f"{cle} : langues {sorted(textes)}"
        for langue in LANGUES:
            assert isinstance(textes[langue], str) and textes[langue].strip(), f"{cle} vide en {langue}"


def test_memes_parametres_dans_les_deux_langues():
    for cle, textes in TRADUCTIONS.items():
        assert _champs(textes["fr"]) == _champs(textes["en"]), cle


def test_toutes_les_cles_utilisees_dans_le_code_existent():
    """Chaque t("cle") écrit en toutes lettres dans le code a sa traduction."""
    motif = re.compile(r"""\bt\(\s*["']([a-z0-9_]+)["']""")
    fichiers = [RACINE / "app.py", *(RACINE / "envirohealth").rglob("*.py")]
    manquantes = {
        (f.name, cle) for f in fichiers for cle in motif.findall(f.read_text(encoding="utf-8"))
        if not existe(cle)
    }
    assert not manquantes, manquantes


def test_cles_construites_a_partir_des_codes():
    """Les clés composées (« gene_forte », « conseil_pollen_moins »…) existent pour chaque code."""
    cles = [f"gene_{c}" for c in config.GENE] + [f"sommeil_{c}" for c in config.SOMMEIL]
    cles += [f"activite_{c}" for c in config.ACTIVITE] + [f"decalage_{d}" for d in config.DECALAGES]
    for cle in config.FACTEURS:
        cles += [f"facteur_{cle}", f"facteur_{cle}_haut", f"facteur_{cle}_bas",
                 f"conseil_{cle}_plus", f"conseil_{cle}_moins"]
    for colonne, seuil in config.SEUILS.items():
        cles += [f"seuil_{colonne}", f"seuil_{colonne}_note", f"source_{seuil.source}"]
    cles += [f"uv_{code}" for _, code in config.ECHELLE_UV]
    cles += [f"scenario_{s}" for s in SCENARIOS] + [f"scenario_court_{s}" for s in SCENARIOS]
    cles += [f"famille_{f}" for f in ("soupcons", "autres")]
    cles += [f"phase_{p}" for p in ("debut", "pistes", "analyse")]
    cles += [f"variable_{v}" for v in VARIABLES] + [f"donnees_{d}" for d in ("perso", "demo")]
    cles += [f"mois_{m}" for m in range(1, 13)] + [f"jour_{j}" for j in range(1, 8)]
    cles += [f"comment_{i}" for i in (1, 2, 3)]
    cles += [f"etape_{e}" for e in ("donnees", "analyse", "decision", "collecte", "stockage", "reglages", "demo")]
    manquantes = [cle for cle in cles if not existe(cle)]
    assert not manquantes, manquantes


# ------------------------------------------------------------ formats
def test_formats_de_date_et_de_nombre():
    with utiliser_langue("fr"):
        assert date_affichee("2026-12-23") == "23/12/2026"
        assert nombre(0.553, 2) == "0,55"
        assert nombre_court(0.05) == "0,05"
        assert date_heure_affichee("2026-12-23T14:05:09") == "23/12/2026 14:05"
    with utiliser_langue("en"):
        assert date_affichee("2026-12-23") == "Dec 23, 2026"
        assert nombre(0.553, 2) == "0.55"
        assert nombre_court(0.05) == "0.05"
    assert nombre(float("nan")) == "—"


def test_t_remplace_les_parametres_et_suit_la_langue():
    assert t("decl_analyse_sur", "fr", n=30) == "Analyse sur 30 notes."
    assert t("decl_analyse_sur", "en", n=30) == "Analysis of 30 notes."
    assert config.FACTEURS["air_froid"].libelle == "Cold air (minimum temperature)"   # défaut : anglais
    with utiliser_langue("fr"):
        assert config.FACTEURS["air_froid"].libelle == "Air froid (température minimale)"


# ------------------------------------------------------------ langue par défaut
def test_anglais_par_defaut():
    assert LANGUE_PAR_DEFAUT == "en"
    assert langue_courante() == "en"
    assert list(LANGUES) == ["fr", "en"]   # le sélecteur affiche « FR | EN »


def test_langue_du_profil():
    # Nouvel utilisateur : anglais.
    base = Base(":memory:")
    assert langue_du_profil(base) == "en"
    # Choix enregistré avec le sélecteur : il est gardé.
    base.ecrire_profil("langue", "fr")
    assert langue_du_profil(base) == "fr"
    base.ecrire_profil("langue", "en")
    assert langue_du_profil(base) == "en"
    # Profil créé quand l'application n'existait qu'en français : il garde le français.
    ancien = Base(":memory:")
    ancien.ecrire_profil("configuration_terminee", True)
    assert langue_du_profil(ancien) == "fr"


# ------------------------------------------------------------ base : des codes, jamais du texte traduit
@pytest.fixture(params=SCENARIOS)
def base_demo(request):
    base = Base(":memory:")
    generer_demo(base, request.param)
    analyser(base, Trace(base))
    return base


def test_journal_ne_contient_que_des_codes(base_demo):
    journal = base_demo.lire_journal()
    assert set(journal["gene"]) <= set(config.GENE)
    assert set(journal["sommeil"]) <= set(config.SOMMEIL)
    assert set(journal["activite"]) <= set(config.ACTIVITE)
    assert set(journal["lieu_nom"]) == {LIEU_DEMO.nom} and LIEU_DEMO.nom.startswith("@")
    assert base_demo.lieu_actuel().libelle == "Fictional town, Demo, Imaginary country"
    with utiliser_langue("fr"):
        assert base_demo.lieu_actuel().libelle == "Ville fictive, Démo, Pays imaginaire"


def test_suivi_ne_contient_que_des_codes(base_demo):
    trace = base_demo.lire_trace()
    assert not trace.empty
    for ligne in trace.itertuples():
        assert existe(f"etape_{ligne.etape}"), ligne.etape
        assert existe(ligne.message), ligne.message


def test_suivi_affiche_dans_les_deux_langues(base_demo):
    """Une même ligne enregistrée s'affiche en français ou en anglais selon la langue choisie."""
    for ligne in base_demo.lire_trace().itertuples():
        with utiliser_langue("fr"):
            fr = ligne_lisible(ligne.etape, ligne.message, ligne.details)
        with utiliser_langue("en"):
            en = ligne_lisible(ligne.etape, ligne.message, ligne.details)
        assert fr[1] != en[1], ligne.message
        # Chaque détail a une étiquette traduite (pas de nom de paramètre brut).
        for texte in (fr[2], en[2]):
            assert "_" not in texte, texte


def test_ancienne_ligne_du_suivi_reste_lisible():
    with utiliser_langue("fr"):
        etape, message, details = ligne_lisible("Décision", "Aucun déclencheur fiable", '{"critere": "p < 0.05"}')
    assert etape == "Décision" and message == "Aucun déclencheur fiable"
    assert ligne_lisible("Décision", "x", None)[0] == "Decision"   # étape traduite en anglais
