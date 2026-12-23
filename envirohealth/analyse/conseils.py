"""Conseils générés UNIQUEMENT à partir des liens retenus par l'analyse.

Chaque conseil dépend du facteur ET du sens réel du lien (+1 ou -1) : un conseil
ne contredit donc jamais le sens observé. Si le sens est inattendu, le conseil
le dit et reste prudent.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..langues import nombre, t
from .phases import Rapport, ResultatTest


def cle_conseil(facteur: str, signe: int) -> str:
    """Clé du texte de conseil pour un facteur et le signe du rho : « conseil_pollution_plus »…

    Il existe un texte pour chaque facteur et chaque sens (voir langues.py).
    """
    return f"conseil_{facteur}_{'plus' if signe > 0 else 'moins'}"


@dataclass
class Conseil:
    facteur: str
    titre: str
    constat: str
    texte: str
    detail: str


def _conseil_pour(resultat: ResultatTest) -> Conseil:
    signe = 1 if resultat.rho > 0 else -1
    moment = t(f"decalage_{resultat.decalage}")
    detail = t("conseil_detail", moment=moment, rho=nombre(resultat.rho, 2),
               p=nombre(resultat.p_holm, 4), n=resultat.n)
    if resultat.contraire_attendu:
        detail += t("conseil_contraire")
    return Conseil(
        facteur=resultat.facteur,
        titre=resultat.libelle,
        constat=t("conseil_constat_texte", sens=resultat.sens, moment=moment),
        texte=t(cle_conseil(resultat.facteur, signe)),
        detail=detail,
    )


def generer_conseils(rapport: Rapport) -> list[Conseil]:
    """Un conseil par facteur retenu (le décalage le plus significatif si les deux le sont).

    Si les deux décalages d'un même facteur sont retenus avec des sens opposés,
    le lien est ambigu : aucun conseil n'est produit pour ce facteur.
    """
    signes: dict[str, set[int]] = {}
    for resultat in rapport.retenus:
        signes.setdefault(resultat.facteur, set()).add(1 if resultat.rho > 0 else -1)

    meilleurs: dict[str, ResultatTest] = {}
    for resultat in rapport.retenus:
        if len(signes[resultat.facteur]) > 1:
            continue
        actuel = meilleurs.get(resultat.facteur)
        if actuel is None or resultat.p_holm < actuel.p_holm:
            meilleurs[resultat.facteur] = resultat
    return [_conseil_pour(r) for r in meilleurs.values()]
