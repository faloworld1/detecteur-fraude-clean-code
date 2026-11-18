"""Tests de la Partie C : bilan comparatif des versions v1 et v2."""

from fraude.evaluation import Metriques
from fraude.rapports.bilan import RapportBilan
from main import main


def test_le_rapport_bilan_affiche_une_colonne_par_version(capsys):
    metriques = {
        "v1": Metriques(trouvees=2, total_fraudes=7, total_alertes=2),
        "v2": Metriques(trouvees=3, total_fraudes=7, total_alertes=3),
    }

    RapportBilan().ecrire(metriques)

    affichage = capsys.readouterr().out
    assert "=== Bilan v1 / v2 ===" in affichage
    assert "2 / 7" in affichage
    assert "3 / 7" in affichage
    assert "29%" in affichage
    assert "43%" in affichage


def test_le_bilan_du_fichier_exemple_montre_que_la_v2_trouve_plus_de_fraudes(capsys, monkeypatch):
    monkeypatch.setattr("main.rich_disponible", lambda: False)  # affichage simple, sans rich

    main(["--bilan", "--fichier", "data/exemple.csv"])

    ligne_trouvees = next(
        ligne for ligne in capsys.readouterr().out.splitlines() if ligne.startswith("Fraudes trouvées")
    )
    assert ligne_trouvees.split()[2:] == ["2", "/", "7", "3", "/", "7"]
