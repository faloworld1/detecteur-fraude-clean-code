"""Partie A — Tests de Transaction, du chargeur et du générateur."""

import dataclasses
from datetime import datetime

import pytest

from fraude.transaction import Transaction
from fraude.chargeur import ChargeurCSV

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


CHEMIN_EXEMPLE = "data/exemple.csv"
EN_TETE = "id_transaction,client,montant,date_heure,ville,pays,est_fraude\n"


def test_chargeur_lit_toutes_les_lignes_de_l_exemple():
    transactions, etiquettes = ChargeurCSV().charger(CHEMIN_EXEMPLE)
    assert len(transactions) == 27
    assert len(etiquettes) == 27


def test_chargeur_trouve_les_fraudes_de_l_exemple():
    _, etiquettes = ChargeurCSV().charger(CHEMIN_EXEMPLE)
    assert sum(etiquettes.values()) == 7


def test_chargeur_convertit_les_types():
    transactions, _ = ChargeurCSV().charger(CHEMIN_EXEMPLE)
    assert transactions[0] == creer_transaction_exemple()


def test_chargeur_fichier_absent():
    with pytest.raises(FileNotFoundError, match="introuvable"):
        ChargeurCSV().charger("data/fichier_qui_n_existe_pas.csv")


def test_chargeur_refuse_un_fichier_sans_les_bonnes_colonnes(tmp_path):
    fichier = tmp_path / "mauvais.csv"
    fichier.write_text("nom,prix\nCamille,3.30\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Colonnes manquantes"):
        ChargeurCSV().charger(str(fichier))


def test_chargeur_ignore_une_ligne_mal_formee(tmp_path):
    fichier = tmp_path / "paiements.csv"
    fichier.write_text(
        EN_TETE
        + "T1,Camille,3.30,2026-09-01 12:10,Paris,France,non\n"
        + "T2,Camille,pas_un_nombre,2026-09-01 12:15,Paris,France,non\n",
        encoding="utf-8",
    )
    with pytest.warns(UserWarning, match="Ligne 3"):
        transactions, etiquettes = ChargeurCSV().charger(str(fichier))
    assert [t.id_transaction for t in transactions] == ["T1"]
    assert etiquettes == {"T1": False}


