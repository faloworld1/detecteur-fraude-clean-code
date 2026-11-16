"""Tests de la Partie C : export des alertes dans un fichier CSV."""

import csv
from datetime import datetime

from fraude.alerte import Alerte
from fraude.detecteurs.base import Signal
from fraude.evaluation import Metriques
from fraude.rapports.export_csv import COLONNES, RapportCSV
from fraude.transaction import Transaction


def creer_alerte(id_transaction: str) -> Alerte:
    """Fabrique une alerte de test pour le paiement indiqué."""
    paiement = Transaction(
        id_transaction, "Camille", 2.0, datetime(2026, 10, 3, 3, 12), "Montréal", "Canada"
    )
    signaux = (Signal(True, 0.3, "horaire inhabituel"), Signal(True, 0.4, "pays jamais visité"))
    return Alerte(paiement, signaux, 0.7, "horaire inhabituel + pays jamais visité")


def lire_csv(chemin) -> list[dict[str, str]]:
    """Relit le fichier produit, ligne par ligne."""
    with open(chemin, encoding="utf-8", newline="") as fichier:
        return list(csv.DictReader(fichier))


def test_ecrit_une_ligne_par_alerte_avec_les_colonnes_du_contrat(tmp_path):
    chemin = tmp_path / "resultats" / "alertes.csv"
    metriques = Metriques(trouvees=1, total_fraudes=1, total_alertes=1)

    RapportCSV(str(chemin)).ecrire([creer_alerte("T011")], metriques)

    lignes = lire_csv(chemin)
    assert list(lignes[0].keys()) == COLONNES
    assert lignes[0]["id_transaction"] == "T011"
    assert lignes[0]["date_heure"] == "2026-10-03 03:12"
    assert lignes[0]["score"] == "0.70"
    assert lignes[0]["explication"] == "horaire inhabituel + pays jamais visité"


def test_sans_alerte_le_fichier_ne_contient_que_les_titres(tmp_path):
    chemin = tmp_path / "alertes.csv"
    metriques = Metriques(trouvees=0, total_fraudes=0, total_alertes=0)

    RapportCSV(str(chemin)).ecrire([], metriques)

    assert chemin.read_text(encoding="utf-8") == ",".join(COLONNES) + "\n"
