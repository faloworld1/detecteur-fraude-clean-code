"""Tests de la Partie C : lancement du programme avec main.py."""

import pytest

from fraude.detecteurs.frequence import DetecteurFrequence
from fraude.detecteurs.seuil import DetecteurSeuil
from main import charger_config, construire_detecteurs, main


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
