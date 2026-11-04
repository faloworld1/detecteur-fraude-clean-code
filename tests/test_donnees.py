"""Partie A — Tests de Transaction, du chargeur et du générateur."""

import dataclasses
from datetime import datetime

import pytest

from fraude.transaction import Transaction


def creer_transaction_exemple() -> Transaction:
    return Transaction(
        id_transaction="T001",
        client="Camille",
        montant=3.30,
        date_heure=datetime(2026, 9, 1, 12, 10),
        ville="Paris",
        pays="France",
    )


def test_transaction_garde_ses_valeurs():
    transaction = creer_transaction_exemple()
    assert transaction.client == "Camille"
    assert transaction.montant == 3.30
    assert transaction.date_heure.hour == 12


def test_transaction_est_immuable():
    transaction = creer_transaction_exemple()
    with pytest.raises(dataclasses.FrozenInstanceError):
        transaction.montant = 999


def test_deux_transactions_identiques_sont_egales():
    # Utile pour comparer des résultats attendus dans les tests des autres parties.
    assert creer_transaction_exemple() == creer_transaction_exemple()