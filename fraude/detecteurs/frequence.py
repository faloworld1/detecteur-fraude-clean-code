"""Partie A — DetecteurFrequence : signale trop de paiements en peu de temps."""

from datetime import timedelta

from fraude.detecteurs.base import Detecteur, Signal
from fraude.transaction import Transaction


class DetecteurFrequence(Detecteur):
    """Signale un client qui dépasse `nombre_max` paiements dans les `fenetre_minutes` dernières minutes."""

    def __init__(self, nombre_max: int, fenetre_minutes: int, poids: float):
        self._nombre_max = nombre_max
        self._fenetre = timedelta(minutes=fenetre_minutes)
        self._poids = poids

    def analyser(self, transaction: Transaction, historique: list[Transaction]) -> Signal:
        if self._compter_paiements_recents(transaction, historique) > self._nombre_max:
            return Signal(True, self._poids, "trop de paiements en peu de temps")
        return Signal(False, 0.0, "")

    def _compter_paiements_recents(self, transaction: Transaction, historique: list[Transaction]) -> int:
        """Nombre de paiements dans la fenêtre, en comptant celui qu'on analyse."""
        debut_fenetre = transaction.date_heure - self._fenetre
        return 1 + sum(1 for paiement in historique if paiement.date_heure >= debut_fenetre)