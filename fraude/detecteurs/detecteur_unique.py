"""Partie A — Version « avant » : un seul détecteur qui choisit sa règle avec des if/elif.

Cette version fonctionne, mais chaque nouvelle règle oblige à modifier cette classe.
"""

from datetime import timedelta

from fraude.detecteurs.base import Detecteur, Signal
from fraude.transaction import Transaction


class DetecteurUnique(Detecteur):
    """Détecteur qui applique la règle correspondant à son type ("seuil" ou "frequence")."""

    def __init__(self, type_detecteur: str, parametres: dict):
        self.type_detecteur = type_detecteur
        self.parametres = parametres

    def analyser(self, transaction: Transaction, historique: list[Transaction]) -> Signal:
        if self.type_detecteur == "seuil":
            if transaction.montant > self.parametres["seuil"]:
                return Signal(True, self.parametres["poids"], "montant au-dessus du seuil")
            return Signal(False, 0.0, "")
        elif self.type_detecteur == "frequence":
            debut_fenetre = transaction.date_heure - timedelta(minutes=self.parametres["fenetre_minutes"])
            nombre_paiements = 1 + len([t for t in historique if t.date_heure >= debut_fenetre])
            if nombre_paiements > self.parametres["nombre_max"]:
                return Signal(True, self.parametres["poids"], "trop de paiements en peu de temps")
            return Signal(False, 0.0, "")
        else:
            raise ValueError(f"Type de détecteur inconnu : {self.type_detecteur}")