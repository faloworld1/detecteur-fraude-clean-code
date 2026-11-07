"""Orchestration des détecteurs et création d'une alerte par paiement."""

from itertools import groupby

from fraude.alerte import Alerte
from fraude.detecteurs.base import Detecteur
from fraude.score import ScoreRisque
from fraude.transaction import Transaction


class Pipeline:
    """Exécute une collection de détecteurs sans connaître leurs règles."""

    def __init__(self, detecteurs: list[Detecteur], score: ScoreRisque) -> None:
        # Copier la liste évite qu'un changement externe modifie le pipeline après sa création.
        self._detecteurs = tuple(detecteurs)
        self._score = score

    def analyser_tout(self, transactions: list[Transaction]) -> list[Alerte]:
        """Analyse les paiements en ordre chronologique avec leur historique passé."""
        transactions_triees = sorted(
            transactions, key=lambda transaction: transaction.date_heure
        )
        historique_par_client: dict[str, list[Transaction]] = {}
        alertes: list[Alerte] = []

        # Les transactions simultanées sont analysées avant d'être ajoutées à l'historique :
        # aucune ne peut ainsi influencer le résultat d'une autre au même instant.
        for _, groupe in groupby(
            transactions_triees, key=lambda transaction: transaction.date_heure
        ):
            transactions_simultanees = list(groupe)
            for transaction in transactions_simultanees:
                historique = historique_par_client.get(transaction.client, [])
                alerte = self._analyser_avec_historique_valide(
                    transaction, historique
                )
                if alerte is not None:
                    alertes.append(alerte)

            for transaction in transactions_simultanees:
                historique_par_client.setdefault(transaction.client, []).append(
                    transaction
                )

        return alertes

    def analyser_transaction(
        self, transaction: Transaction, historique: list[Transaction]
    ) -> Alerte | None:
        """Analyse un paiement isolé, comme lors d'une démonstration interactive."""
        historique_valide = sorted(
            (
                paiement
                for paiement in historique
                if paiement.client == transaction.client
                and paiement.date_heure < transaction.date_heure
            ),
            key=lambda paiement: paiement.date_heure,
        )
        return self._analyser_avec_historique_valide(transaction, historique_valide)

    def _analyser_avec_historique_valide(
        self, transaction: Transaction, historique: list[Transaction]
    ) -> Alerte | None:
        signaux = [
            # Chaque détecteur reçoit sa propre liste pour qu'une mutation accidentelle
            # ne contamine ni l'historique du pipeline ni les détecteurs suivants.
            detecteur.analyser(transaction, list(historique))
            for detecteur in self._detecteurs
        ]
        signaux_declenches = tuple(signal for signal in signaux if signal.declenche)
        score = self._score.calculer(signaux)

        # Un seuil configuré à zéro ne doit pas créer une alerte sans aucun signalement.
        if not signaux_declenches or not self._score.est_alerte(score):
            return None

        return Alerte(
            transaction=transaction,
            signaux=signaux_declenches,
            score=score,
            explication=" + ".join(signal.raison for signal in signaux_declenches),
        )
