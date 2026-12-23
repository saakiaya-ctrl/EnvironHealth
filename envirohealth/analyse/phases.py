"""Choix de la vue selon le nombre de notes, et analyse statistique.

- moins de 10 notes : phase « debut » (soupçons + niveaux du jour + compteur) ;
- 10 à 29 notes     : phase « pistes » (soupçons seulement, confiance faible) ;
- 30 notes et plus  : phase « analyse » (tests de Spearman + correction de Holm).

Les 30 notes ne sont pas forcément consécutives.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

from .. import config
from ..langues import t
from .preparation import construire_tableau
from .statistiques import holm, spearman
from .trace import trace_ou_muette


@dataclass
class ResultatTest:
    """Résultat d'un test (un facteur, un décalage)."""

    facteur: str
    decalage: str            # "j0" (jour même) ou "j1" (veille)
    famille: str             # "soupcons" ou "autres"
    n: int
    rho: float
    p_brute: float
    p_holm: float | None = None
    teste: bool = True       # False si trop peu de paires
    retenu: bool = False

    @property
    def libelle(self) -> str:
        return config.FACTEURS[self.facteur].libelle

    @property
    def sens(self) -> str:
        return phrase_sens(self.facteur, self.rho)

    @property
    def contraire_attendu(self) -> bool:
        return est_contraire(self.facteur, self.rho)


@dataclass
class Piste:
    """Tendance observée pour un soupçon entre 10 et 29 notes (confiance faible)."""

    facteur: str
    decalage: str
    n: int
    rho: float

    @property
    def libelle(self) -> str:
        return config.FACTEURS[self.facteur].libelle

    @property
    def nette(self) -> bool:
        return not math.isnan(self.rho) and abs(self.rho) >= config.SEUIL_RHO_PISTE

    @property
    def sens(self) -> str:
        return phrase_sens(self.facteur, self.rho)

    @property
    def contraire_attendu(self) -> bool:
        return est_contraire(self.facteur, self.rho)


@dataclass
class Rapport:
    """Résultat complet de l'analyse, utilisé par l'interface."""

    phase: str
    n_notes: int
    soupcons: list[str]
    pistes: list[Piste] = field(default_factory=list)
    resultats_soupcons: list[ResultatTest] = field(default_factory=list)
    resultats_autres: list[ResultatTest] = field(default_factory=list)

    @property
    def notes_avant_pistes(self) -> int:
        return max(0, config.NOTES_POUR_PISTES - self.n_notes)

    @property
    def notes_avant_analyse(self) -> int:
        return max(0, config.NOTES_POUR_ANALYSE - self.n_notes)

    @property
    def retenus(self) -> list[ResultatTest]:
        return [r for r in self.resultats_soupcons + self.resultats_autres if r.retenu]


# ---------------------------------------------------------------------------
# Sens du lien
# ---------------------------------------------------------------------------

def phrase_sens(cle_facteur: str, rho: float) -> str:
    """Décrit le sens RÉEL du lien observé, qu'il soit attendu ou non."""
    facteur = config.FACTEURS[cle_facteur]
    if rho is None or math.isnan(rho) or rho == 0:
        return t("sens_aucun")
    situation = facteur.quand_haut if rho > 0 else facteur.quand_bas
    return t("sens_phrase", situation=situation)


def est_contraire(cle_facteur: str, rho: float) -> bool:
    """Vrai si le sens observé est l'inverse de celui attendu pour ce facteur."""
    attendu = config.FACTEURS[cle_facteur].sens_attendu
    if attendu is None or rho is None or math.isnan(rho) or rho == 0:
        return False
    return (rho > 0) != (attendu > 0)


# ---------------------------------------------------------------------------
# Analyse
# ---------------------------------------------------------------------------

def determiner_phase(n_notes: int) -> str:
    if n_notes >= config.NOTES_POUR_ANALYSE:
        return "analyse"
    if n_notes >= config.NOTES_POUR_PISTES:
        return "pistes"
    return "debut"


def _signature(journal, environnement, soupcons) -> str:
    """Empreinte des données : l'analyse n'est retracée que si elles ont changé."""
    contenu = (
        journal.drop(columns=["cree_le"], errors="ignore").to_csv(index=False)
        + environnement.drop(columns=["recupere_le"], errors="ignore").to_csv(index=False)
        + ",".join(soupcons)
    )
    return hashlib.sha256(contenu.encode("utf-8")).hexdigest()


def _tester_famille(tableau, cles: list[str], famille: str, trace) -> list[ResultatTest]:
    """Teste une famille de facteurs (jour même + veille) puis applique Holm à cette famille."""
    resultats = []
    for cle in cles:
        facteur = config.FACTEURS[cle]
        for decalage in config.DECALAGES:
            rho, p, n = spearman(tableau[f"{facteur.colonne}_{decalage}"], tableau["gene"])
            teste = n >= config.PAIRES_MIN_TEST and not math.isnan(rho)
            resultat = ResultatTest(cle, decalage, famille, n, rho, p, teste=teste)
            resultats.append(resultat)
            if teste:
                trace.noter("analyse", "trace_test_spearman",
                            {"facteur": cle, "decalage": decalage,
                             "rho": round(rho, 3), "p_brute": round(p, 4), "n": n})
            else:
                trace.noter("analyse", "trace_test_non_realise",
                            {"facteur": cle, "decalage": decalage, "raison": "donnees_insuffisantes",
                             "paires": n, "minimum": config.PAIRES_MIN_TEST})

    testes = [r for r in resultats if r.teste]
    corrigees = holm([r.p_brute for r in testes])
    for resultat, p_corrigee in zip(testes, corrigees):
        resultat.p_holm = p_corrigee
        resultat.retenu = p_corrigee < config.SEUIL_P and abs(resultat.rho) >= config.SEUIL_RHO
    if testes:
        trace.noter("analyse", "trace_holm", {
            "famille": famille, "nombre": len(testes),
            "tests": [{"facteur": r.facteur, "decalage": r.decalage, "p": round(r.p_holm, 4)} for r in testes],
        })
    return resultats


def analyser(base, trace=None) -> Rapport:
    """Lit la base, choisit la phase et calcule pistes ou tests.

    La trace n'est écrite que si les données ont changé depuis la dernière analyse,
    pour éviter de répéter les mêmes lignes à chaque affichage.
    """
    journal = base.lire_journal()
    environnement = base.lire_environnement()
    soupcons = [s for s in base.lire_profil("soupcons", []) if s in config.FACTEURS]

    signature = _signature(journal, environnement, soupcons)
    if trace is not None and base.lire_profil("signature_analyse") == signature:
        trace = None
    trace_active = trace is not None
    trace = trace_ou_muette(trace)

    n_notes = len(journal)
    phase = determiner_phase(n_notes)
    rapport = Rapport(phase=phase, n_notes=n_notes, soupcons=soupcons)
    trace.noter("donnees", "trace_donnees_recues",
                {"notes": n_notes, "journees": len(environnement), "phase": phase, "soupcons": soupcons})

    if phase == "debut":
        trace.noter("analyse", "trace_phase_debut", {"restantes": rapport.notes_avant_pistes})
    else:
        tableau = construire_tableau(journal, environnement)

        if phase == "pistes":
            # Pistes : seulement les soupçons, décalage où le lien est le plus marqué.
            for cle in soupcons:
                facteur = config.FACTEURS[cle]
                candidates = []
                for decalage in config.DECALAGES:
                    rho, _, n = spearman(tableau[f"{facteur.colonne}_{decalage}"], tableau["gene"])
                    if n >= config.PAIRES_MIN_PISTE and not math.isnan(rho):
                        candidates.append(Piste(cle, decalage, n, rho))
                if candidates:
                    piste = max(candidates, key=lambda c: abs(c.rho))
                    rapport.pistes.append(piste)
                    trace.noter("analyse", "trace_piste",
                                {"facteur": cle, "decalage": piste.decalage,
                                 "rho": round(piste.rho, 3), "n": piste.n})
                else:
                    trace.noter("analyse", "trace_piste_impossible",
                                {"facteur": cle, "raison": "trop_peu_donnees"})
        else:
            # Analyse : d'abord les soupçons, puis les autres facteurs (familles séparées).
            autres = [cle for cle in config.FACTEURS if cle not in soupcons]
            rapport.resultats_soupcons = _tester_famille(tableau, soupcons, "soupcons", trace)
            rapport.resultats_autres = _tester_famille(tableau, autres, "autres", trace)

            if rapport.retenus:
                trace.noter("decision", "trace_retenus", {"retenus": [
                    {"facteur": r.facteur, "decalage": r.decalage,
                     "rho": round(r.rho, 3), "p": round(r.p_holm, 4)} for r in rapport.retenus
                ]})
            else:
                trace.noter("decision", "trace_aucun_retenu",
                            {"critere": {"seuil_p": config.SEUIL_P, "seuil_rho": config.SEUIL_RHO}})

    if trace_active:
        base.ecrire_profil("signature_analyse", signature)
    return rapport
