"""Partie C — Tests de l'examen détaillé et de l'écran de verdict (interface rich)."""

import io
from datetime import datetime, timedelta

import pytest

pytest.importorskip("rich")

from rich.console import Console  # noqa: E402

from fraude.evaluation import Metriques  # noqa: E402
from fraude.examen import Examinateur, resume_habitudes  # noqa: E402
from fraude.interface import Accueil, Action, EcranComparaison, EcranVerdict  # noqa: E402
from fraude.menu_demo import RetourAccueil  # noqa: E402
from fraude.score import ScoreRisque  # noqa: E402
from fraude.transaction import Transaction  # noqa: E402
from main import charger_config, construire_detecteurs_nommes, main  # noqa: E402

CONFIG = charger_config("config.json")
JOUR_DEMO = datetime(2026, 12, 1)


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


def paiement(montant: float, heure: int, ville: str, pays: str, client: str = "Camille") -> Transaction:
    """Un paiement de démo, daté du 01/12/2026 à l'heure indiquée."""
    return Transaction("DEMO", client, montant, JOUR_DEMO + timedelta(hours=heure), ville, pays)


def examinateur_v2() -> Examinateur:
    return Examinateur(construire_detecteurs_nommes(CONFIG, "v2"), ScoreRisque(CONFIG["seuil_alerte"]))


def texte_affiche(examen) -> str:
    """Affiche l'écran dans une console invisible et renvoie le texte obtenu."""
    console = Console(file=io.StringIO(), width=100, record=True)
    EcranVerdict(console, CONFIG["seuil_alerte"]).afficher(examen)
    return console.export_text()


def test_l_examen_garde_le_resultat_de_chaque_detecteur():
    examen = examinateur_v2().examiner(paiement(2, 3, "Montréal", "Canada"), historique_de_camille())

    assert [ligne.detecteur for ligne in examen.lignes] == CONFIG["detecteurs_par_version"]["v2"]
    assert {ligne.detecteur for ligne in examen.lignes_declenchees} == {"horaire", "lieu"}
    assert examen.score == pytest.approx(0.7)
    assert examen.est_alerte


def test_un_paiement_habituel_donne_un_examen_sans_alerte():
    examen = examinateur_v2().examiner(paiement(45, 20, "Paris", "France"), historique_de_camille())

    assert examen.lignes_declenchees == ()
    assert examen.score == 0
    assert not examen.est_alerte


def test_l_examen_n_utilise_ni_le_futur_ni_les_autres_clients():
    autres = [
        paiement(5, 3, "Montréal", "Canada", client="Lucas"),
        Transaction("F", "Camille", 5, JOUR_DEMO + timedelta(days=3), "Montréal", "Canada"),
    ]

    examen = examinateur_v2().examiner(paiement(2, 3, "Montréal", "Canada"), historique_de_camille() + autres)

    assert len(examen.historique) == 6
    assert examen.est_alerte


def test_le_resume_des_habitudes_decrit_ville_heures_et_montants():
    assert resume_habitudes(historique_de_camille()) == "Paris, entre 8 h et 20 h, 3 € à 38 €"
    assert resume_habitudes([]) == "pas encore d'historique"


def test_l_ecran_de_verdict_affiche_l_alerte_et_ses_raisons():
    examen = examinateur_v2().examiner(paiement(2, 3, "Montréal", "Canada"), historique_de_camille())

    texte = texte_affiche(examen)

    assert "PAIEMENT SUSPECT" in texte
    assert "Deux contrôles trouvent ce paiement inhabituel pour Camille." in texte
    assert "+0,3" in texte and "+0,4" in texte
    assert "0,70 / 1" in texte


def test_l_ecran_de_verdict_affiche_un_paiement_normal():
    examen = examinateur_v2().examiner(paiement(45, 20, "Paris", "France"), historique_de_camille())

    texte = texte_affiche(examen)

    assert "PAIEMENT NORMAL" in texte
    assert "rien d'inhabituel" in texte


def test_l_ecran_de_comparaison_affiche_chaque_version_et_ses_nouveaux_detecteurs():
    metriques = {
        "v1": Metriques(trouvees=4, total_fraudes=20, total_alertes=5),
        "v2": Metriques(trouvees=8, total_fraudes=20, total_alertes=12),
    }
    console = Console(file=io.StringIO(), width=100, record=True)

    EcranComparaison(console).afficher(metriques, {"v1": ["seuil", "frequence"],
                                                   "v2": ["seuil", "frequence", "horaire", "lieu", "statistique"]}, 5000)

    texte = console.export_text()
    assert "Les mêmes 5 000 paiements, 20 fraudes cachées" in texte
    assert "4 / 20" in texte and "8 / 20" in texte
    assert "+ heure, pays, habitudes" in texte
    assert "la v2 trouve 8 fraudes sur 20, contre 4 pour la v1" in texte


def test_le_bilan_avec_rich_affiche_l_ecran_de_comparaison(capsys):
    main(["--bilan", "--fichier", "data/exemple.csv"])

    texte = capsys.readouterr().out
    assert "Comparer les versions" in texte
    assert "2 / 7" in texte and "3 / 7" in texte


def creer_accueil(reponses: list[str], appels: list[str]) -> tuple[Accueil, Console]:
    """Un accueil avec deux fausses actions, qui lit les réponses données au lieu du clavier."""
    console = Console(file=io.StringIO(), width=100, record=True)
    a_lire = iter(reponses)

    def lire(question: str) -> str:
        """Comme le clavier : quand il n'y a plus rien à lire, Python lève EOFError."""
        try:
            return next(a_lire)
        except StopIteration:
            raise EOFError from None

    actions = [
        Action("1", "🎯", "Tester un paiement", "la démo", lambda: appels.append("démo")),
        Action("2", "📊", "Comparer les versions", "le bilan", lambda: appels.append("bilan")),
    ]
    accueil = Accueil(console, actions, ["5 000 paiements", "30 clients"], lire=lire)
    return accueil, console


def test_l_accueil_affiche_le_titre_les_cartes_et_la_barre_d_aide():
    accueil, console = creer_accueil(["Q"], [])

    accueil.lancer()

    texte = console.export_text()
    assert "Tester un paiement" in texte and "Comparer les versions" in texte
    assert "5 000 paiements" in texte
    assert "AIDE" in texte and "quitter" in texte


def test_l_accueil_lance_l_action_choisie_puis_revient():
    appels: list[str] = []
    accueil, _ = creer_accueil(["2", "", "1", "", "q"], appels)

    accueil.lancer()

    assert appels == ["bilan", "démo"]


def test_un_choix_invalide_a_l_accueil_affiche_un_message_sans_planter():
    accueil, console = creer_accueil(["9", "Q"], [])

    accueil.lancer()

    assert "Choix invalide : tapez 1, 2 ou Q." in console.export_text()


def test_l_accueil_s_arrete_proprement_quand_plus_rien_n_est_lu():
    appels: list[str] = []
    accueil, _ = creer_accueil([], appels)

    accueil.lancer()

    assert appels == []


def test_taper_q_dans_une_action_revient_a_l_accueil_sans_pause():
    console = Console(file=io.StringIO(), width=100, record=True)
    reponses = iter(["1", "Q"])

    def action_abandonnee() -> None:
        raise RetourAccueil

    accueil = Accueil(console, [Action("1", "🎯", "Tester", "la démo", action_abandonnee)], [],
                      lire=lambda question: next(reponses))

    accueil.lancer()

    assert "À bientôt !" in console.export_text()


def test_ecran_analyse_montre_les_alertes_et_le_bilan():
    from pathlib import Path

    from rich.console import Console

    import main
    from fraude.interface import EcranAnalyse

    config = main.charger_config(main.CHEMIN_CONFIG)
    fichier = Path(__file__).parent.parent / "data" / "exemple.csv"
    transactions, etiquettes = main.ChargeurCSV().charger(str(fichier))
    alertes, metriques = main._analyser(config, transactions, etiquettes, "v2")
    console = Console(record=True, width=100)

    EcranAnalyse(console).afficher(alertes, metriques, etiquettes, "v2", "alertes.csv")

    texte = console.export_text()
    assert "Analyser le fichier" in texte
    assert "Bilan de la détection" in texte
    assert f"{metriques.trouvees} / {metriques.total_fraudes}" in texte
    assert all(alerte.transaction.id_transaction in texte for alerte in alertes)
