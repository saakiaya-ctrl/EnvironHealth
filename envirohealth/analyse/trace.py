"""Suivi de l'IA : chaque étape (données reçues, tests, résultats) est notée dans la base."""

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
