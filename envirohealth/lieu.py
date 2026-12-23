"""Représentation d'un lieu (ville choisie ou position de l'utilisateur)."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .langues import t

# Les noms fixes (« Ma position », lieu de la démo) sont enregistrés sous forme de code
# commençant par « @ », puis traduits à l'affichage : la base ne contient aucun texte traduit.
PREFIXE_CODE = "@"
ANCIENS_NOMS = {"Ma position": "lieu_ma_position"}   # bases créées avant les langues


def traduire_nom(nom: str | None) -> str:
    """Nom affichable : un code « @cle » est traduit, un nom de ville est gardé tel quel."""
    nom = nom or ""
    if nom.startswith(PREFIXE_CODE):
        return t(nom[len(PREFIXE_CODE):])
    if nom in ANCIENS_NOMS:
        return t(ANCIENS_NOMS[nom])
    return nom


def arrondir(coordonnee: float) -> float:
    """Arrondit une coordonnée à 2 décimales (environ 1 km), pour la vie privée et le cache."""
    return round(float(coordonnee), 2)


@dataclass(frozen=True)
class Lieu:
    """Un lieu : nom lisible et coordonnées arrondies à 2 décimales."""

    nom: str
    region: str
    pays: str
    latitude: float
    longitude: float

    def __post_init__(self) -> None:
        # On force l'arrondi, quel que soit le constructeur appelé.
        object.__setattr__(self, "latitude", arrondir(self.latitude))
        object.__setattr__(self, "longitude", arrondir(self.longitude))

    @property
    def libelle(self) -> str:
        """Texte affiché : « Nom, Région, Pays »."""
        morceaux = [traduire_nom(m) for m in (self.nom, self.region, self.pays) if m]
        return ", ".join(morceaux)

    @property
    def cle(self) -> tuple[float, float]:
        """Clé géographique utilisée dans la base."""
        return (self.latitude, self.longitude)

    def vers_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def depuis_dict(cls, donnees: dict | None) -> "Lieu | None":
        if not donnees:
            return None
        return cls(
            nom=donnees.get("nom", ""),
            region=donnees.get("region", ""),
            pays=donnees.get("pays", ""),
            latitude=donnees["latitude"],
            longitude=donnees["longitude"],
        )
