"""Contrat commun des détecteurs et de leurs résultats."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from math import isfinite

from fraude.transaction import Transaction


def valider_poids(poids: float) -> None:
    """Applique la même validation aux poids configurés et aux signaux produits."""
    if (
        not isinstance(poids, (int, float))
        or isinstance(poids, bool)
        or not isfinite(poids)
    ):
        raise ValueError("Le poids doit être un nombre fini.")
    if not 0 <= poids <= 1:
        raise ValueError("Le poids doit être compris entre 0 et 1.")


@dataclass(frozen=True)
class Signal:
    """Résultat immuable de l'analyse d'un détecteur."""

    declenche: bool
    poids: float
    raison: str

    def __post_init__(self) -> None:
        if not isinstance(self.declenche, bool):
            raise TypeError("declenche doit être un booléen.")
        valider_poids(self.poids)
        if not self.declenche and self.poids != 0:
            raise ValueError("Un signal non déclenché doit avoir un poids nul.")
        if not isinstance(self.raison, str):
            raise TypeError("raison doit être une chaîne de caractères.")
        if self.declenche and not self.raison.strip():
            raise ValueError("Un signal déclenché doit expliquer sa raison.")


class Detecteur(ABC):
    """Interface des détecteurs, indépendamment de leur règle concrète."""

    @abstractmethod
    def analyser(
        self, transaction: Transaction, historique: list[Transaction]
    ) -> Signal:
        """Indique si la transaction est suspecte pour ce détecteur."""
