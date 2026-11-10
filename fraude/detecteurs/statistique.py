"""Détecteur statistique v2 des montants atypiques pour un client."""

from math import isfinite
from statistics import fmean, pstdev

from fraude.detecteurs.base import Signal, valider_poids
from fraude.detecteurs.habitudes import DetecteurHabitudes
from fraude.transaction import Transaction


def _montant_est_fini(montant: float) -> bool:
    """Écarte les valeurs non numériques et non finies avant tout calcul statistique."""
    return (
        isinstance(montant, (int, float))
        and not isinstance(montant, bool)
        and isfinite(montant)
    )


class DetecteurStatistique(DetecteurHabitudes):
    """Signale un montant situé à plus de N écarts-types de la moyenne passée.

    L'écart-type de population est utilisé car l'historique disponible constitue
    l'ensemble des observations antérieures du client pour cette analyse.
    """

    def __init__(
        self,
        ecarts_types_max: float,
        poids: float,
        historique_minimum: int,
    ) -> None:
        super().__init__(historique_minimum)
        if (
            not isinstance(ecarts_types_max, (int, float))
            or isinstance(ecarts_types_max, bool)
            or not isfinite(ecarts_types_max)
            or ecarts_types_max < 0
        ):
            raise ValueError("ecarts_types_max doit être un nombre fini positif ou nul.")
        valider_poids(poids)
        self.ecarts_types_max = float(ecarts_types_max)
        self.poids = float(poids)

    def analyser(
        self, transaction: Transaction, historique: list[Transaction]
    ) -> Signal:
        signal_historique = self.signal_si_historique_insuffisant(historique)
        if signal_historique is not None:
            return signal_historique

        montants = [paiement.montant for paiement in historique]
        if not _montant_est_fini(transaction.montant) or not all(
            _montant_est_fini(montant) for montant in montants
        ):
            raise ValueError("Les montants doivent etre finis.")

        moyenne = fmean(montants)
        ecart_type = pstdev(montants)
        distance = abs(transaction.montant - moyenne)

        # Avec une dispersion nulle, tout montant différent de la moyenne est atypique.
        est_atypique = (
            distance > 0
            if ecart_type == 0
            else distance > self.ecarts_types_max * ecart_type
        )
        if not est_atypique:
            return Signal(False, 0.0, "")

        return Signal(True, self.poids, "montant très éloigné des habitudes du client")
