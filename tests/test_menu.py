"""Partie C — Tests du menu de démo (27 combinaisons, pari silencieux, choix invalide)."""

from datetime import datetime, timedelta
from itertools import product

import pytest

from fraude.chargeur import ChargeurCSV
from fraude.menu_demo import MenuDemo, RetourAccueil
from fraude.pipeline import Pipeline
from fraude.score import ScoreRisque
from fraude.transaction import Transaction
from main import charger_config, construire_detecteurs

CONFIG = charger_config("config.json")
REGLAGES_DEMO = CONFIG["demo"]


def pipeline_v2() -> Pipeline:
    """Le pipeline utilisé par la démo, avec les détecteurs de la v2."""
    return Pipeline(construire_detecteurs(CONFIG, "v2"), ScoreRisque(CONFIG["seuil_alerte"]))


def historique_de_camille() -> list[Transaction]:
    """Six paiements habituels de Camille : le midi et le soir, à Paris, de petits montants."""
    debut = datetime(2026, 9, 1)
    habitudes = [(3.30, 12), (38.00, 8), (14.50, 20), (3.30, 12), (22.00, 16), (15.20, 20)]
    return [
        Transaction(
            f"H{numero}", "Camille", montant, debut + timedelta(days=numero, hours=heure), "Paris", "France"
        )
        for numero, (montant, heure) in enumerate(habitudes)
    ]


def creer_menu(reponses: list[str] | None = None) -> tuple[MenuDemo, list[str]]:
    """Crée un menu qui lit les réponses données au lieu du clavier, et garde ce qu'il affiche."""
    affichages: list[str] = []
    a_lire = iter(reponses or [])
    menu = MenuDemo(
        REGLAGES_DEMO,
        pipeline_v2(),
        historique_de_camille(),
        lire=lambda question: next(a_lire),
        afficher=affichages.append,
    )
    return menu, affichages


def verdict_attendu(montant: float, heure: str, pays: str) -> bool:
    """Règles de config.json appliquées à la main, pour l'historique de Camille ci-dessus."""
    reglages = CONFIG["detecteurs"]
    score = 0.0
    if montant > reglages["seuil"]["seuil"]:
        score += reglages["seuil"]["poids"]
    if montant == 1500:  # très loin de ses petites dépenses habituelles
        score += reglages["statistique"]["poids"]
    if heure == "03:00":  # Camille ne paie jamais la nuit
        score += reglages["horaire"]["poids"]
    if pays != "France":  # Camille n'a jamais payé à l'étranger
        score += reglages["lieu"]["poids"]
    return score >= CONFIG["seuil_alerte"]


COMBINAISONS = list(product(range(3), range(3), range(3)))


@pytest.mark.parametrize("choix_montant, choix_heure, choix_lieu", COMBINAISONS)
def test_les_27_combinaisons_donnent_le_verdict_attendu(choix_montant, choix_heure, choix_lieu):
    menu, _ = creer_menu()
    montant = menu.montants[choix_montant]
    heure = menu.heures[choix_heure]
    lieu = menu.lieux[choix_lieu]

    alerte = menu.analyser(montant, heure, lieu)

    assert (alerte is not None) == verdict_attendu(montant, heure, lieu.pays)


def test_la_combinaison_de_secours_declenche_une_alerte_avec_ses_deux_raisons():
    menu, affichages = creer_menu(["", "", ""])

    alerte = menu.lancer()

    assert alerte is not None
    assert "horaire inhabituel" in alerte.explication
    assert "pays jamais visité" in alerte.explication
    assert any(ligne.startswith("ALERTE") for ligne in affichages)


def test_un_choix_invalide_est_redemande_sans_planter():
    menu, affichages = creer_menu(["4", "abc", "3", "2", "1"])

    menu.lancer()

    assert affichages.count("Choix invalide : tapez 1, 2 ou 3, ou appuyez sur Entrée.") == 2
    assert any("1 500 € — 20:00 — Paris" in ligne for ligne in affichages)


def test_une_combinaison_de_secours_hors_des_choix_donne_une_erreur_claire():
    reglages = dict(REGLAGES_DEMO, combinaison_secours={"montant": 999, "heure": "03:00", "lieu": "Paris"})

    with pytest.raises(ValueError, match="combinaison de secours"):
        MenuDemo(reglages, pipeline_v2(), historique_de_camille())


def test_pari_silencieux_seul_le_paiement_suspect_declenche_une_alerte():
    transactions, _ = ChargeurCSV().charger(CONFIG["fichiers"]["exemple"])
    paris = {"T001", "T010", "T011"}  # repas du CROUS, abonnement transport, 2 € à 3 h au Canada

    alertes = pipeline_v2().analyser_tout(transactions)

    signales = {alerte.transaction.id_transaction for alerte in alertes} & paris
    assert signales == {"T011"}


def test_taper_q_pendant_les_questions_ramene_a_l_accueil():
    menu, _ = creer_menu(["2", "q"])

    with pytest.raises(RetourAccueil):
        menu.lancer()
