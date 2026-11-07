"""Détecteur v2 qui compare les périodes horaires aux habitudes du client."""

from fraude.detecteurs.base import Signal, valider_poids
from fraude.detecteurs.habitudes import DetecteurHabitudes
from fraude.transaction import Transaction


class DetecteurHoraire(DetecteurHabitudes):
    """Signale une période de six heures jamais observée dans l'historique.

    Des blocs de six heures donnent une règle compréhensible et moins sensible
    aux minutes exactes qu'une comparaison heure par heure.
    """

    HEURES_PAR_PERIODE = 6

    def __init__(
        self,
        poids: float,
        historique_minimum: int = 5,
    ) -> None:
        super().__init__(historique_minimum)
        valider_poids(poids)
        self.poids = float(poids)

    def analyser(
        self, transaction: Transaction, historique: list[Transaction]
    ) -> Signal:
        if not self.historique_suffisant(historique):
            return Signal(False, 0.0, "historique insuffisant")

        periode_transaction = transaction.date_heure.hour // self.HEURES_PAR_PERIODE
        periodes_connues = {
            paiement.date_heure.hour // self.HEURES_PAR_PERIODE
            for paiement in historique
        }
        if periode_transaction in periodes_connues:
            return Signal(False, 0.0, "")

        return Signal(True, self.poids, "horaire inhabituel pour le client")
