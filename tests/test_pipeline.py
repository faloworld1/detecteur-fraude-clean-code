"""Tests du contrat et du moteur de détection (Partie B)."""

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta

import pytest

from fraude.alerte import Alerte
from fraude.detecteurs.base import Detecteur, Signal
from fraude.detecteurs.habitudes import DetecteurHabitudes
from fraude.detecteurs.horaire import DetecteurHoraire
from fraude.detecteurs.statistique import DetecteurStatistique
from fraude.pipeline import Pipeline
from fraude.score import ScoreRisque
from fraude.transaction import Transaction


def creer_transaction(
    identifiant: str,
    date_heure: datetime,
    *,
    client: str = "Camille",
    montant: float = 20.0,
) -> Transaction:
    return Transaction(
        id_transaction=identifiant,
        client=client,
        montant=montant,
        date_heure=date_heure,
        ville="Paris",
        pays="France",
    )


class DetecteurFixe(Detecteur):
    """Fournit un résultat choisi pour isoler les tests du comportement du pipeline."""

    def __init__(self, signal: Signal) -> None:
        self.signal = signal
        self.historique_recu: dict[str, list[Transaction]] = {}

    def analyser(
        self, transaction: Transaction, historique: list[Transaction]
    ) -> Signal:
        self.historique_recu[transaction.id_transaction] = list(historique)
        return self.signal


class DetecteurHabitudesTest(DetecteurHabitudes):
    def analyser(
        self, transaction: Transaction, historique: list[Transaction]
    ) -> Signal:
        return Signal(False, 0.0, "")


def test_plusieurs_signaux_produisent_une_alerte_avec_toutes_les_raisons() -> None:
    transaction = creer_transaction("t1", datetime(2026, 11, 1, 12))
    pipeline = Pipeline(
        detecteurs=[
            DetecteurFixe(Signal(True, 0.3, "montant inhabituel")),
            DetecteurFixe(Signal(True, 0.4, "heure inhabituelle")),
            DetecteurFixe(Signal(False, 0.0, "")),
        ],
        score=ScoreRisque(seuil_alerte=0.5),
    )

    alertes = pipeline.analyser_tout([transaction])

    assert len(alertes) == 1
    assert alertes[0].transaction == transaction
    assert alertes[0].signaux == (
        Signal(True, 0.3, "montant inhabituel"),
        Signal(True, 0.4, "heure inhabituelle"),
    )
    assert alertes[0].score == pytest.approx(0.7)
    assert alertes[0].explication == "montant inhabituel + heure inhabituelle"


def test_score_sans_signalement_ne_produit_pas_d_alerte() -> None:
    transaction = creer_transaction("t1", datetime(2026, 11, 1, 12))
    pipeline = Pipeline(
        [DetecteurFixe(Signal(False, 0.0, ""))],
        ScoreRisque(seuil_alerte=0.5),
    )

    assert pipeline.analyser_tout([transaction]) == []


def test_score_sous_le_seuil_ne_produit_pas_d_alerte() -> None:
    transaction = creer_transaction("t1", datetime(2026, 11, 1, 12))
    pipeline = Pipeline(
        [DetecteurFixe(Signal(True, 0.4, "un seul indice"))],
        ScoreRisque(seuil_alerte=0.5),
    )

    assert pipeline.analyser_tout([transaction]) == []


def test_score_egal_au_seuil_declenche_une_alerte() -> None:
    transaction = creer_transaction("t1", datetime(2026, 11, 1, 12))
    pipeline = Pipeline(
        [DetecteurFixe(Signal(True, 0.5, "indice suffisant"))],
        ScoreRisque(seuil_alerte=0.5),
    )

    assert len(pipeline.analyser_tout([transaction])) == 1


def test_score_est_plafonne_a_un() -> None:
    score = ScoreRisque(seuil_alerte=0.5)

    resultat = score.calculer(
        [Signal(True, 0.8, "première raison"), Signal(True, 0.7, "seconde raison")]
    )

    assert resultat == 1.0
    assert score.est_alerte(resultat)


def test_seuil_zero_ne_cree_pas_d_alerte_sans_signal_declenche() -> None:
    transaction = creer_transaction("t1", datetime(2026, 11, 1, 12))
    pipeline = Pipeline([], ScoreRisque(seuil_alerte=0))

    assert pipeline.analyser_tout([transaction]) == []


def test_pipeline_peut_recevoir_un_nouveau_detecteur_sans_modification() -> None:
    transaction = creer_transaction("t1", datetime(2026, 11, 1, 12))
    nouveau_detecteur = DetecteurFixe(Signal(True, 0.5, "nouvelle règle"))
    pipeline = Pipeline([nouveau_detecteur], ScoreRisque(seuil_alerte=0.5))

    alertes = pipeline.analyser_tout([transaction])

    assert alertes[0].explication == "nouvelle règle"


def test_historique_est_chronologique_filtre_par_client_et_strictement_anterieur() -> None:
    date = datetime(2026, 11, 1, 12)
    paiement_futur = creer_transaction("futur", date + timedelta(hours=1))
    paiement_egal = creer_transaction("egal", date)
    paiement_passe = creer_transaction("passe", date - timedelta(hours=1))
    autre_client = creer_transaction(
        "autre", date - timedelta(hours=2), client="Alex"
    )
    detecteur = DetecteurFixe(Signal(False, 0.0, ""))
    pipeline = Pipeline([detecteur], ScoreRisque(seuil_alerte=0.5))

    pipeline.analyser_tout(
        [paiement_futur, paiement_egal, autre_client, paiement_passe]
    )

    assert detecteur.historique_recu["passe"] == []
    assert detecteur.historique_recu["egal"] == [paiement_passe]
    assert detecteur.historique_recu["futur"] == [paiement_passe, paiement_egal]


def test_paiements_simultanes_ne_sont_pas_dans_l_historique_les_uns_des_autres() -> None:
    date = datetime(2026, 11, 1, 12)
    premier = creer_transaction("premier", date)
    second = creer_transaction("second", date)
    detecteur = DetecteurFixe(Signal(False, 0.0, ""))
    pipeline = Pipeline([detecteur], ScoreRisque(seuil_alerte=0.5))

    pipeline.analyser_tout([premier, second])

    assert detecteur.historique_recu == {"premier": [], "second": []}


def test_analyse_d_une_transaction_filtre_et_trie_l_historique_fourni() -> None:
    date = datetime(2026, 11, 1, 12)
    transaction = creer_transaction("analyse", date)
    passe_recent = creer_transaction("recent", date - timedelta(hours=1))
    passe_ancien = creer_transaction("ancien", date - timedelta(hours=2))
    futur = creer_transaction("futur", date + timedelta(hours=1))
    autre_client = creer_transaction(
        "autre", date - timedelta(hours=3), client="Alex"
    )
    detecteur = DetecteurFixe(Signal(False, 0.0, ""))
    pipeline = Pipeline([detecteur], ScoreRisque(seuil_alerte=0.5))

    pipeline.analyser_transaction(
        transaction, [passe_recent, futur, autre_client, passe_ancien]
    )

    assert detecteur.historique_recu["analyse"] == [passe_ancien, passe_recent]


def test_detecteur_habitudes_utilise_le_minimum_configure() -> None:
    detecteur = DetecteurHabitudesTest(historique_minimum=2)
    historique = [creer_transaction("1", datetime(2026, 11, 1))]

    assert not detecteur.historique_suffisant(historique)
    assert detecteur.historique_suffisant(historique + historique)
    assert detecteur.signal_si_historique_insuffisant(historique) == Signal(
        False, 0.0, "historique insuffisant"
    )
    assert detecteur.signal_si_historique_insuffisant(historique + historique) is None


def test_un_detecteur_ne_peut_pas_muter_l_historique_partage() -> None:
    class DetecteurQuiMutile(Detecteur):
        def analyser(
            self, transaction: Transaction, historique: list[Transaction]
        ) -> Signal:
            historique.clear()
            return Signal(False, 0.0, "")

    date = datetime(2026, 11, 1, 12)
    precedent = creer_transaction("precedent", date - timedelta(hours=1))
    courant = creer_transaction("courant", date)
    observateur = DetecteurFixe(Signal(False, 0.0, ""))
    pipeline = Pipeline(
        [DetecteurQuiMutile(), observateur], ScoreRisque(seuil_alerte=0.5)
    )

    pipeline.analyser_tout([precedent, courant])

    assert observateur.historique_recu["courant"] == [precedent]


def test_detecteur_horaire_compare_les_blocs_de_six_heures() -> None:
    historique = [
        creer_transaction(str(index), datetime(2026, 11, 1, 8 + index % 4))
        for index in range(5)
    ]
    detecteur = DetecteurHoraire(poids=0.3, historique_minimum=5)

    signal_inhabituel = detecteur.analyser(
        creer_transaction("nuit", datetime(2026, 11, 2, 2)), historique
    )
    signal_habituel = detecteur.analyser(
        creer_transaction("matin", datetime(2026, 11, 2, 10)), historique
    )

    assert signal_inhabituel == Signal(
        True, 0.3, "horaire inhabituel pour le client"
    )
    assert signal_habituel == Signal(False, 0.0, "")


def test_detecteur_horaire_ne_conclut_pas_sans_historique_suffisant() -> None:
    detecteur = DetecteurHoraire(poids=0.3, historique_minimum=2)

    signal = detecteur.analyser(
        creer_transaction("nuit", datetime(2026, 11, 2, 2)),
        [creer_transaction("1", datetime(2026, 11, 1, 8))],
    )

    assert signal == Signal(False, 0.0, "historique insuffisant")


def test_detecteur_statistique_ne_plante_pas_sans_historique_suffisant() -> None:
    detecteur = DetecteurStatistique(
        ecarts_types_max=3, poids=0.4, historique_minimum=2
    )

    signal = detecteur.analyser(
        creer_transaction("nouveau", datetime(2026, 11, 2), montant=100),
        [creer_transaction("1", datetime(2026, 11, 1), montant=10)],
    )

    assert signal == Signal(False, 0.0, "historique insuffisant")


def test_detecteur_statistique_signale_un_montant_eloigne_de_la_moyenne() -> None:
    historique = [
        creer_transaction(str(index), datetime(2026, 11, index + 1), montant=10)
        for index in range(5)
    ]
    detecteur = DetecteurStatistique(
        ecarts_types_max=3, poids=0.4, historique_minimum=5
    )

    signal = detecteur.analyser(
        creer_transaction("atypique", datetime(2026, 11, 10), montant=11),
        historique,
    )

    assert signal == Signal(
        True, 0.4, "montant très éloigné des habitudes du client"
    )


def test_detecteur_statistique_ne_signale_pas_un_montant_conforme() -> None:
    historique = [
        creer_transaction(str(index), datetime(2026, 11, index + 1), montant=10)
        for index in range(5)
    ]
    detecteur = DetecteurStatistique(
        ecarts_types_max=3, poids=0.4, historique_minimum=5
    )

    signal = detecteur.analyser(
        creer_transaction("habituel", datetime(2026, 11, 10), montant=10),
        historique,
    )

    assert signal == Signal(False, 0.0, "")


def test_detecteur_statistique_ne_signale_pas_exactement_la_limite_configuree() -> None:
    historique = [
        creer_transaction(str(index), datetime(2026, 11, index + 1), montant=montant)
        for index, montant in enumerate([9, 11, 9, 11])
    ]
    detecteur = DetecteurStatistique(
        ecarts_types_max=3, poids=0.4, historique_minimum=4
    )

    signal = detecteur.analyser(
        creer_transaction("limite", datetime(2026, 11, 10), montant=13),
        historique,
    )

    assert signal == Signal(False, 0.0, "")


@pytest.mark.parametrize(
    "montant",
    [float("nan"), float("inf"), float("-inf")],
    ids=["nan", "positif-infini", "negatif-infini"],
)
def test_detecteur_statistique_refuse_un_montant_non_fini(montant: float) -> None:
    historique = [
        creer_transaction(str(index), datetime(2026, 11, index + 1), montant=10)
        for index in range(5)
    ]
    detecteur = DetecteurStatistique(
        ecarts_types_max=3, poids=0.4, historique_minimum=5
    )

    with pytest.raises(ValueError, match="montants doivent etre finis"):
        detecteur.analyser(
            creer_transaction("non-fini", datetime(2026, 11, 10), montant=montant),
            historique,
        )


def test_detecteur_statistique_refuse_un_historique_avec_montant_non_fini() -> None:
    historique = [
        creer_transaction(str(index), datetime(2026, 11, index + 1), montant=10)
        for index in range(4)
    ]
    historique.append(
        creer_transaction("non-fini", datetime(2026, 11, 6), montant=float("nan"))
    )
    detecteur = DetecteurStatistique(
        ecarts_types_max=3, poids=0.4, historique_minimum=5
    )

    with pytest.raises(ValueError, match="montants doivent etre finis"):
        detecteur.analyser(
            creer_transaction("courant", datetime(2026, 11, 10), montant=10),
            historique,
        )


def test_signaux_et_alertes_sont_immutables() -> None:
    transaction = creer_transaction("t1", datetime(2026, 11, 1))
    signal = Signal(True, 0.5, "raison")
    alerte = Alerte(transaction, (signal,), 0.5, "raison")

    with pytest.raises(FrozenInstanceError):
        signal.declenche = False  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        alerte.score = 0.0  # type: ignore[misc]


@pytest.mark.parametrize("seuil", [-0.1, 1.1, float("nan"), float("inf")])
def test_score_refuse_un_seuil_invalide(seuil: float) -> None:
    with pytest.raises(ValueError):
        ScoreRisque(seuil_alerte=seuil)


@pytest.mark.parametrize("poids", [-0.1, 1.1, float("nan"), float("inf")])
def test_signal_refuse_un_poids_invalide(poids: float) -> None:
    with pytest.raises(ValueError):
        Signal(True, poids, "raison")
