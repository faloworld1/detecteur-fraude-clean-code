"""Comportements partagés par les détecteurs fondés sur l'historique client."""

from fraude.detecteurs.base import Detecteur, Signal
from fraude.transaction import Transaction


class DetecteurHabitudes(Detecteur):
    """Centralise le minimum d'observations requis par les détecteurs d'habitudes."""

    def __init__(self, historique_minimum: int) -> None:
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

    def signal_si_historique_insuffisant(
        self, historique: list[Transaction]
    ) -> Signal | None:
        """Centralise la réponse commune des détecteurs sans historique suffisant."""
        if self.historique_suffisant(historique):
            return None

        return Signal(False, 0.0, "historique insuffisant")
