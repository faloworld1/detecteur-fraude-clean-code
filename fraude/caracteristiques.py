"""Partie A — Transforme un paiement en nombres, pour que le modèle LOF puisse le comparer aux autres."""

import math
from collections import defaultdict
from datetime import timedelta
from statistics import mean

from fraude.transaction import Transaction

HEURES_PAR_JOUR = 24
NOMS_CARACTERISTIQUES = ("ecart_montant", "part_heure", "nouveau_pays", "paiements_recents")


class ExtracteurCaracteristiques:
    """Décrit un paiement par 4 nombres, en le comparant au passé de son client."""

    def __init__(self, ecart_heures: int, fenetre_minutes: int):
        if ecart_heures < 0 or fenetre_minutes <= 0:
            raise ValueError("L'écart d'heures doit être positif et la fenêtre plus grande que 0.")
        self._ecart_heures = ecart_heures
        self._fenetre = timedelta(minutes=fenetre_minutes)

    def extraire(self, transaction: Transaction, historique: list[Transaction]) -> list[float]:
        """Renvoie les 4 nombres, dans l'ordre de NOMS_CARACTERISTIQUES."""
        if not historique:
            raise ValueError("Il faut au moins un paiement passé pour comparer.")
        return [
            self._ecart_montant(transaction, historique),
            self._part_heure(transaction, historique),
            self._nouveau_pays(transaction, historique),
            self._paiements_recents(transaction, historique),
        ]

    def extraire_tout(self, transactions: list[Transaction],
                      historique_minimum: int) -> list[tuple[Transaction, list[float]]]:
        """Les 4 nombres de chaque paiement qui a au moins `historique_minimum` paiements avant lui."""
        par_client = defaultdict(list)
        for paiement in sorted(transactions, key=lambda t: t.date_heure):
            par_client[paiement.client].append(paiement)
        resultats = []
        for paiements in par_client.values():
            for paiement in paiements:
                historique = [p for p in paiements if p.date_heure < paiement.date_heure]
                if len(historique) >= historique_minimum:
                    resultats.append((paiement, self.extraire(paiement, historique)))
        return resultats

    @staticmethod
    def _ecart_montant(transaction: Transaction, historique: list[Transaction]) -> float:
        """0 = montant habituel ; +0,69 = deux fois plus ; -0,69 = deux fois moins."""
        if transaction.montant <= 0:
            raise ValueError(f"Montant impossible à comparer : {transaction.montant}")
        montant_habituel = mean(paiement.montant for paiement in historique)
        return math.log(transaction.montant / montant_habituel)

    def _part_heure(self, transaction: Transaction, historique: list[Transaction]) -> float:
        """Part des paiements passés faits à peu près à la même heure (de 0 à 1)."""
        heure = transaction.date_heure.hour
        proches = [p for p in historique if self._ecart_entre_heures(heure, p.date_heure.hour) <= self._ecart_heures]
        return len(proches) / len(historique)

    @staticmethod
    def _nouveau_pays(transaction: Transaction, historique: list[Transaction]) -> float:
        """1 si le client n'a jamais payé dans ce pays, sinon 0."""
        pays_connus = {paiement.pays for paiement in historique}
        return 0.0 if transaction.pays in pays_connus else 1.0

    def _paiements_recents(self, transaction: Transaction, historique: list[Transaction]) -> float:
        """Nombre de paiements passés dans la fenêtre juste avant celui-ci."""
        debut = transaction.date_heure - self._fenetre
        return float(sum(1 for paiement in historique if debut <= paiement.date_heure < transaction.date_heure))

    @staticmethod
    def _ecart_entre_heures(heure_a: int, heure_b: int) -> int:
        """Écart sur le cadran d'une horloge : 23 h et 0 h sont à 1 heure d'écart, pas 23."""
        ecart = abs(heure_a - heure_b)
        return min(ecart, HEURES_PAR_JOUR - ecart)