"""Partie A — DetecteurSeuil : signale un montant au-dessus d'un seuil."""

from fraude.detecteurs.base import Detecteur, Signal
from fraude.transaction import Transaction


class DetecteurSeuil(Detecteur):
    """Signale un paiement dont le montant est strictement supérieur au seuil."""

    def __init__(self, seuil: float, poids: float):
        self._seuil = seuil
        self._poids = poids

    def analyser(self, transaction: Transaction, historique: list[Transaction]) -> Signal:
        if transaction.montant > self._seuil:
            return Signal(True, self._poids, "montant au-dessus du seuil")
        return Signal(False, 0.0, "")