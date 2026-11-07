"""Modèle immuable d'une alerte émise par le pipeline."""

from dataclasses import dataclass

from fraude.detecteurs.base import Signal
from fraude.transaction import Transaction


@dataclass(frozen=True)
class Alerte:
    """Paiement suspect et raisons des détecteurs qui ont contribué au score."""

    transaction: Transaction
    signaux: tuple[Signal, ...]
    score: float
    explication: str
