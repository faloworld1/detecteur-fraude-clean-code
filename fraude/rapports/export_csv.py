"""Partie C — RapportCSV : écrit les alertes dans un fichier CSV. Voir CONTRAT.md, section 10."""

import csv
from pathlib import Path

from fraude.alerte import Alerte
from fraude.chargeur import FORMAT_DATE
from fraude.evaluation import Metriques
from fraude.rapports.base import Rapport

COLONNES = ["id_transaction", "client", "montant", "date_heure", "ville", "pays", "score", "explication"]


class RapportCSV(Rapport):
    """Écrit une ligne par alerte dans un fichier CSV, par exemple pour le bonus Scala."""

    def __init__(self, chemin: str) -> None:
        self.chemin = Path(chemin)

    def ecrire(self, alertes: list[Alerte], metriques: Metriques) -> None:
        """Écrit les alertes ; le bilan chiffré reste affiché par les autres rapports."""
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        with self.chemin.open("w", encoding="utf-8", newline="") as fichier:
            ecrivain = csv.writer(fichier, lineterminator="\n")
            ecrivain.writerow(COLONNES)
            for alerte in alertes:
                ecrivain.writerow(self._ligne(alerte))

    @staticmethod
    def _ligne(alerte: Alerte) -> list[str]:
        """Transforme une alerte en ligne du fichier, dans l'ordre des COLONNES."""
        paiement = alerte.transaction
        return [
            paiement.id_transaction,
            paiement.client,
            f"{paiement.montant:.2f}",
            paiement.date_heure.strftime(FORMAT_DATE),
            paiement.ville,
            paiement.pays,
            f"{alerte.score:.2f}",
            alerte.explication,
        ]
