"""Suivi de l'IA : chaque étape (données reçues, tests, résultats) est notée dans la base.

Seuls des codes sont enregistrés : l'étape ("analyse"), la clé du message
("trace_test_spearman") et des détails faits de codes et de nombres
({"facteur": "pollution", "decalage": "j1", "rho": 0.55}). L'onglet « Suivi de l'IA »
les traduit dans la langue choisie au moment de l'affichage.
"""

from __future__ import annotations


class Trace:
    """Enregistre les étapes dans la table trace_ia de la base."""

    def __init__(self, base) -> None:
        self.base = base

    def noter(self, etape: str, message: str, details: dict | None = None) -> None:
        self.base.ajouter_trace(etape, message, details)


class TraceMuette:
    """Trace qui n'enregistre rien (analyse déjà tracée, ou tests automatiques)."""

    def noter(self, etape: str, message: str, details: dict | None = None) -> None:
        pass


def trace_ou_muette(trace):
    """Évite d'écrire `if trace:` partout."""
    return trace if trace is not None else TraceMuette()
