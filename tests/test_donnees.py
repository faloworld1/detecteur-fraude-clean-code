"""Partie A — Tests de Transaction, du chargeur et du générateur."""

import dataclasses
from datetime import datetime

import pytest

from fraude.transaction import Transaction
from fraude.chargeur import ChargeurCSV
from fraude.generateur import GenerateurDonnees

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


CONFIG_TEST = {
    "generateur": {
        "graine": 42,
        "nombre_clients": 10,
        "nombre_transactions": 520,
        "nombre_fraudes": 20,
        "date_debut": "2026-09-01",
        "date_fin": "2026-11-30",
    }
}


def generer_fichier(dossier, nom: str = "paiements.csv"):
    """Lance le générateur dans un dossier temporaire et renvoie le chemin du fichier."""
    chemin = dossier / nom
    GenerateurDonnees(CONFIG_TEST).generer(str(chemin))
    return chemin


def test_generateur_meme_graine_meme_fichier(tmp_path):
    premier = generer_fichier(tmp_path, "premier.csv")
    second = generer_fichier(tmp_path, "second.csv")
    assert premier.read_text(encoding="utf-8") == second.read_text(encoding="utf-8")


def test_generateur_produit_un_fichier_relisible(tmp_path):
    transactions, etiquettes = ChargeurCSV().charger(str(generer_fichier(tmp_path)))
    assert len(transactions) == 500
    assert not any(etiquettes.values())


def test_generateur_identifiants_uniques(tmp_path):
    transactions, _ = ChargeurCSV().charger(str(generer_fichier(tmp_path)))
    identifiants = [t.id_transaction for t in transactions]
    assert len(set(identifiants)) == len(identifiants)


def test_generateur_dates_dans_la_periode(tmp_path):
    transactions, _ = ChargeurCSV().charger(str(generer_fichier(tmp_path)))
    assert all(datetime(2026, 9, 1) <= t.date_heure < datetime(2026, 12, 1) for t in transactions)


def test_generateur_contient_les_habitudes_de_camille(tmp_path):
    transactions, _ = ChargeurCSV().charger(str(generer_fichier(tmp_path)))
    camille = [t for t in transactions if t.client == "Camille"]
    assert any(t.montant == 3.30 and t.date_heure.hour == 12 for t in camille)
    assert any(t.montant == 38.00 and t.date_heure.day == 1 for t in camille)
    