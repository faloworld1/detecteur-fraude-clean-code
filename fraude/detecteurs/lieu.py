"""Partie A — DetecteurLieu : signale un paiement dans un pays jamais visité par le client."""

from fraude.detecteurs.base import Signal, valider_poids
from fraude.detecteurs.habitudes import DetecteurHabitudes
from fraude.transaction import Transaction


class DetecteurLieu(DetecteurHabitudes):
    """Signale un paiement fait dans un pays absent de l'historique du client."""

    def __init__(self, poids: float, historique_minimum: int):
        super().__init__(historique_minimum)
        valider_poids(poids)
        self._poids = poids

    def analyser(self, transaction: Transaction, historique: list[Transaction]) -> Signal:
        signal_historique = self.signal_si_historique_insuffisant(historique)
        if signal_historique is not None:
            return signal_historique
        pays_connus = {paiement.pays for paiement in historique}
        if transaction.pays not in pays_connus:
            return Signal(True, self._poids, "pays jamais visité par le client")
        return Signal(False, 0.0, "")
