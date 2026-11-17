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
        "nombre_clients": 30,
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


def test_generateur_produit_un_fichier_relisible_avec_les_fraudes(tmp_path):
    transactions, etiquettes = ChargeurCSV().charger(str(generer_fichier(tmp_path)))
    assert len(transactions) == 520
    assert sum(etiquettes.values()) == 20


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

def charger_fichier_genere(dossier):
    """Génère un fichier puis renvoie les paiements et la liste des fraudes."""
    transactions, etiquettes = ChargeurCSV().charger(str(generer_fichier(dossier)))
    fraudes = [t for t in transactions if etiquettes[t.id_transaction]]
    return transactions, etiquettes, fraudes


def test_generateur_refuse_trop_peu_de_clients():
    config = {"generateur": {**CONFIG_TEST["generateur"], "nombre_clients": 5}}
    with pytest.raises(ValueError, match="au moins"):
        GenerateurDonnees(config)


def test_camille_ne_paie_jamais_la_nuit_ni_a_l_etranger(tmp_path):
    transactions, _, _ = charger_fichier_genere(tmp_path)
    paiements_camille = [t for t in transactions if t.client == "Camille"]
    assert all(t.pays == "France" for t in paiements_camille)
    assert all(t.date_heure.hour >= 6 for t in paiements_camille)


def test_quatre_fraudes_de_nuit_a_l_etranger(tmp_path):
    _, _, fraudes = charger_fichier_genere(tmp_path)
    fraudes_de_nuit = [f for f in fraudes if f.pays != "France" and 2 <= f.date_heure.hour < 4]
    assert len(fraudes_de_nuit) == 4

def test_fraude_a_l_etranger_dans_un_pays_jamais_visite(tmp_path):
    transactions, _, fraudes = charger_fichier_genere(tmp_path)
    for fraude in (f for f in fraudes if f.pays != "France"):
        autres_paiements_dans_ce_pays = [
            t for t in transactions
            if t.client == fraude.client and t.pays == fraude.pays and t.id_transaction != fraude.id_transaction
        ]
        assert autres_paiements_dans_ce_pays == []


def test_un_pays_etranger_n_est_pas_toujours_une_fraude(tmp_path):
    transactions, etiquettes, _ = charger_fichier_genere(tmp_path)
    assert any(t.pays != "France" and not etiquettes[t.id_transaction] for t in transactions)


def test_un_gros_montant_n_est_pas_toujours_une_fraude(tmp_path):
    transactions, etiquettes, fraudes = charger_fichier_genere(tmp_path)
    assert sum(1 for f in fraudes if f.montant >= 1200) == 4
    assert any(t.montant >= 1200 and not etiquettes[t.id_transaction] for t in transactions)