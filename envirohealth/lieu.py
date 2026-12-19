"""Représentation d'un lieu (ville choisie ou position de l'utilisateur)."""

from __future__ import annotations

from dataclasses import asdict, dataclass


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
        morceaux = [m for m in (self.nom, self.region, self.pays) if m]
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
