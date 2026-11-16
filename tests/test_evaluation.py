"""Tests de la Partie C : évaluation et rapport dans la console."""

from datetime import datetime

import pytest

from fraude.alerte import Alerte
from fraude.detecteurs.base import Signal
from fraude.evaluation import Evaluateur, Metriques
from fraude.rapports.console import RapportConsole
from fraude.transaction import Transaction

ETIQUETTES = {"T1": True, "T2": True, "T3": False, "T4": True, "T5": False}


def creer_alerte(id_transaction: str) -> Alerte:
    """Fabrique une alerte de test pour le paiement indiqué."""
    paiement = Transaction(
        id_transaction, "Camille", 2.0, datetime(2026, 10, 3, 3, 12), "Montréal", "Canada"
    )
    signal = Signal(True, 0.5, "pays jamais visité")
    return Alerte(paiement, (signal,), 0.5, "pays jamais visité")


def test_compte_fraudes_trouvees_manquees_et_fausses_alertes():
    alertes = [creer_alerte("T1"), creer_alerte("T2"), creer_alerte("T3")]

    metriques = Evaluateur().evaluer(alertes, ETIQUETTES)

    assert metriques.trouvees == 2
    assert metriques.manquees == 1
    assert metriques.fausses_alertes == 1


def test_calcule_precision_et_rappel_sur_un_exemple_connu():
    metriques = Metriques(trouvees=3, total_fraudes=4, total_alertes=6)

    assert metriques.precision == 0.5
    assert metriques.rappel == 0.75


def test_rapport_console_affiche_les_alertes_et_le_bilan(capsys):
    metriques = Metriques(trouvees=2, total_fraudes=3, total_alertes=3)

    RapportConsole().ecrire([creer_alerte("T1")], metriques)

    affichage = capsys.readouterr().out
    assert "T1" in affichage
    assert "Fraudes trouvées : 2 sur 3" in affichage


def test_aucune_alerte_ni_fraude_ne_provoque_pas_de_division_par_zero():
    sans_alerte = Evaluateur().evaluer([], ETIQUETTES)
    sans_rien = Metriques(trouvees=0, total_fraudes=0, total_alertes=0)

    assert sans_alerte.precision == 0.0
    assert sans_rien.rappel == 0.0


def test_une_alerte_sans_etiquette_donne_une_erreur_claire():
    with pytest.raises(ValueError, match="sans étiquette : T99"):
        Evaluateur().evaluer([creer_alerte("T99")], ETIQUETTES)
