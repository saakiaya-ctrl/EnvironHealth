"""Conseils générés UNIQUEMENT à partir des liens retenus par l'analyse.

Chaque conseil dépend du facteur ET du sens réel du lien (+1 ou -1) : un conseil
ne contredit donc jamais le sens observé. Si le sens est inattendu, le conseil
le dit et reste prudent.
"""

from __future__ import annotations

from dataclasses import dataclass

from .. import config
from .phases import Rapport, ResultatTest

# (facteur, signe du rho) -> texte du conseil
CONSEILS: dict[tuple[str, int], str] = {
    ("pollution", +1): (
        "Consultez chaque jour la qualité de l'air. Quand les PM2.5 dépassent 15 µg/m³ "
        "(valeur guide de l'OMS), limitez les efforts dehors, surtout près des grands axes, "
        "et aérez votre logement aux heures les moins polluées."
    ),
    ("pollution", -1): (
        "Votre gêne est plus forte les jours où les PM2.5 sont basses. Ce lien inhabituel ne "
        "justifie aucune mesure contre la pollution : regardez avec votre médecin ce qui "
        "accompagne ces jours-là (air plus froid, vent, pollens...)."
    ),
    ("pollen", +1): (
        "Suivez les bulletins polliniques. Les jours chargés, gardez les fenêtres fermées aux "
        "heures de pic, rincez vos cheveux le soir et évitez de sécher le linge dehors."
    ),
    ("pollen", -1): (
        "Votre gêne est plus forte les jours où il y a peu de pollen : le pollen ne semble pas en "
        "cause. Aucune mesure anti-pollen n'est suggérée ; parlez de ce constat à votre médecin."
    ),
    ("air_froid", -1): (
        "Par temps froid, couvrez votre nez et votre bouche (écharpe), respirez par le nez et "
        "commencez tout effort dehors par un échauffement progressif."
    ),
    ("air_froid", +1): (
        "Votre gêne est plus forte quand il fait doux : l'air froid ne semble pas en cause. "
        "La douceur s'accompagne parfois de pollens ou de pollution ; parlez-en à votre médecin."
    ),
    ("humidite", +1): (
        "Les jours humides, aérez brièvement, gardez l'humidité intérieure entre 40 et 60 % "
        "(un hygromètre aide) et surveillez l'apparition de moisissures."
    ),
    ("humidite", -1): (
        "Votre gêne est plus forte quand l'air est sec. Évitez de surchauffer le logement, "
        "buvez régulièrement et demandez à votre médecin si un humidificateur est adapté."
    ),
    ("manque_sommeil", +1): (
        "Visez des horaires de sommeil réguliers. Attention : l'asthme lui-même peut écourter "
        "les nuits ; si des symptômes vous réveillent, signalez-le à votre médecin."
    ),
    ("manque_sommeil", -1): (
        "Votre gêne est plus forte après des nuits longues : rien n'indique qu'il faille dormir "
        "moins. Des nuits longues peuvent refléter une fatigue ou une infection ; parlez-en à votre médecin."
    ),
    ("sport_exterieur", +1): (
        "Avant une activité dehors, faites un échauffement progressif et demandez à votre médecin "
        "s'il faut adapter votre traitement à l'effort. Les jours défavorables, préférez une activité en intérieur."
    ),
    ("sport_exterieur", -1): (
        "Les jours actifs dehors sont associés à moins de gêne : rien n'indique qu'il faille "
        "réduire votre activité. Continuez à bouger, à votre rythme."
    ),
    ("uv", +1): (
        "Les jours de fort indice UV sont souvent chauds et riches en ozone : évitez les efforts "
        "dehors entre 12 h et 16 h."
    ),
    ("uv", -1): (
        "Votre gêne est plus forte les jours où l'indice UV est bas (temps couvert, saison froide). "
        "Le soleil ne semble pas en cause ; parlez de ce constat à votre médecin."
    ),
}


@dataclass
class Conseil:
    titre: str
    constat: str
    texte: str
    detail: str


def _conseil_pour(resultat: ResultatTest) -> Conseil:
    signe = 1 if resultat.rho > 0 else -1
    moment = config.DECALAGES[resultat.decalage]
    detail = (
        f"Lien mesuré avec la valeur de {moment} : ρ = {resultat.rho:.2f}, "
        f"p corrigée (Holm) = {resultat.p_holm:.4f}, sur {resultat.n} jours."
    )
    if resultat.contraire_attendu:
        detail += " Ce sens est contraire à celui habituellement décrit pour l'asthme."
    return Conseil(
        titre=resultat.libelle,
        constat=f"{resultat.sens} ({moment}).",
        texte=CONSEILS[(resultat.facteur, signe)],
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
