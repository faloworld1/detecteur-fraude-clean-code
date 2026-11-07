"""Comportements partagés par les détecteurs fondés sur l'historique client."""

from fraude.detecteurs.base import Detecteur
from fraude.transaction import Transaction


class DetecteurHabitudes(Detecteur):
    """Centralise le minimum d'observations requis par les détecteurs d'habitudes."""

    def __init__(self, historique_minimum: int = 5) -> None:
        if (
            not isinstance(historique_minimum, int)
            or isinstance(historique_minimum, bool)
            or historique_minimum < 1
        ):
            raise ValueError("historique_minimum doit être un entier positif.")

        self.historique_minimum = historique_minimum

    def historique_suffisant(self, historique: list[Transaction]) -> bool:
        """Évite de conclure sur des habitudes à partir de trop peu d'observations."""
        return len(historique) >= self.historique_minimum
