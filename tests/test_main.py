"""Tests de la Partie C : lancement du programme avec main.py."""

from datetime import datetime

import pytest

from fraude.chargeur import ChargeurCSV
from fraude.detecteurs.frequence import DetecteurFrequence
from fraude.detecteurs.lof import DetecteurLOF
from fraude.detecteurs.seuil import DetecteurSeuil
from fraude.transaction import Transaction
from main import _analyser, charger_config, construire_detecteurs, main, preparer_detecteurs


def test_la_v1_utilise_les_detecteurs_seuil_et_frequence():
    detecteurs = construire_detecteurs(charger_config("config.json"), "v1")

    assert [type(detecteur) for detecteur in detecteurs] == [DetecteurSeuil, DetecteurFrequence]


def test_une_version_inconnue_donne_une_erreur_claire():
    with pytest.raises(ValueError, match="Version inconnue"):
        construire_detecteurs(charger_config("config.json"), "v9")


def test_un_fichier_absent_affiche_un_message_clair_sans_planter(capsys):
    with pytest.raises(SystemExit) as sortie:
        main(["--fichier", "fichier_qui_n_existe_pas.csv"])

    assert sortie.value.code == 1
    assert "introuvable" in capsys.readouterr().err


def test_l_analyse_v1_du_fichier_exemple_affiche_un_bilan(capsys):
    main(["--fichier", "data/exemple.csv", "--version", "v1"])

    assert "Bilan de la détection" in capsys.readouterr().out


def config_avec_v3() -> dict:
    """La configuration du projet, avec une version v3 = v2 + le détecteur LOF."""
    config = charger_config("config.json")
    versions = dict(config["detecteurs_par_version"])
    versions["v3"] = [*versions["v2"], "lof"]
    return {**config, "detecteurs_par_version": versions}


def test_le_lof_est_entraine_avant_l_analyse_et_trouve_au_moins_autant_que_la_v2():
    config = config_avec_v3()
    transactions, etiquettes = ChargeurCSV().charger(config["fichiers"]["paiements"])

    _, metriques_v2 = _analyser(config, transactions, etiquettes, "v2")
    _, metriques_v3 = _analyser(config, transactions, etiquettes, "v3")

    assert metriques_v3.trouvees >= metriques_v2.trouvees


def test_le_lof_n_apprend_que_sur_les_paiements_d_avant_fin_apprentissage(monkeypatch):
    config = config_avec_v3()
    transactions, _ = ChargeurCSV().charger(config["fichiers"]["paiements"])
    fin = datetime.fromisoformat(config["detecteurs"]["lof"]["fin_apprentissage"])
    recus: list[Transaction] = []
    monkeypatch.setattr(DetecteurLOF, "entrainer", lambda lof, paiements: recus.extend(paiements))

    preparer_detecteurs(config, "v3", transactions)

    assert recus and all(paiement.date_heure < fin for paiement in recus)
    assert len(recus) < len(transactions)


def test_un_fichier_trop_petit_pour_le_lof_ignore_la_v3_avec_un_message(capsys, monkeypatch):
    monkeypatch.setattr("main.charger_config", lambda chemin: config_avec_v3())
    monkeypatch.setattr("main.rich_disponible", lambda: False)

    main(["--bilan", "--fichier", "data/exemple.csv"])

    sortie = capsys.readouterr().out
    assert "Version v3 ignorée" in sortie
    assert "Bilan v1 / v2" in sortie
