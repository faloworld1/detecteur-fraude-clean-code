"""Partie A — Classe Transaction : un paiement, immuable."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Transaction:
    """Un paiement enregistré, qui ne peut plus être modifié après sa création.

    L'étiquette « fraude » n'en fait volontairement pas partie :
    seule l'évaluation (Partie C) connaît la réponse.
    """

    id_transaction: str
    client: str
    montant: float
    date_heure: datetime
    ville: str
    pays: str