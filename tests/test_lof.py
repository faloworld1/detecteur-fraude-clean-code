"""Tests de la Partie A : DetecteurLOF (détecteur de machine learning)."""

from datetime import datetime, timedelta

import pytest

from fraude.caracteristiques import ExtracteurCaracteristiques
from fraude.detecteurs.lof import DetecteurLOF
from fraude.pipeline import Pipeline
from fraude.score import ScoreRisque
from fraude.transaction import Transaction

NOMBRE_VOISINS = 5
SEUIL = 10.0
POIDS = 0.3
HISTORIQUE_MINIMUM = 5
DEBUT = datetime(2026, 9, 1)


def creer_paiement(client, montant, date_heure, pays="France"):
    return Transaction("T", client, montant, date_heure, "Paris", pays)


def paiements_ordinaires(client, montant_moyen, heure):
    """30 jours de paiements ordinaires : un par jour, vers la même heure, en France."""
    return [creer_paiement(client, montant_moyen + jour % 3, DEBUT + timedelta(days=jour, hours=heure, minutes=jour))
            for jour in range(30)]


def creer_detecteur():
    extracteur = ExtracteurCaracteristiques(ecart_heures=1, fenetre_minutes=20)
    return DetecteurLOF(extracteur, NOMBRE_VOISINS, SEUIL, POIDS, HISTORIQUE_MINIMUM)


@pytest.fixture
def septembre():
    return (paiements_ordinaires("Lina", 10.0, 12) + paiements_ordinaires("Hugo", 40.0, 18)
            + paiements_ordinaires("Zoé", 25.0, 9))


@pytest.fixture
def detecteur_entraine(septembre):
    detecteur = creer_detecteur()
    detecteur.entrainer(septembre)
    return detecteur


def historique_de(client, septembre):
    return [paiement for paiement in septembre if paiement.client == client]


def test_paiement_ordinaire_n_est_pas_signale(detecteur_entraine, septembre):
    paiement = creer_paiement("Lina", 11.0, datetime(2026, 10, 5, 12, 40))
    signal = detecteur_entraine.analyser(paiement, historique_de("Lina", septembre))
    assert not signal.declenche


def test_petit_paiement_la_nuit_a_l_etranger_est_signale(detecteur_entraine, septembre):
    paiement = creer_paiement("Lina", 2.0, datetime(2026, 10, 5, 3, 0), "Canada")
    signal = detecteur_entraine.analyser(paiement, historique_de("Lina", septembre))
    assert signal.declenche
    assert signal.poids == POIDS
    assert "modèle" in signal.raison


def test_score_plus_eleve_pour_un_paiement_isole(detecteur_entraine, septembre):
    historique = historique_de("Lina", septembre)
    ordinaire = creer_paiement("Lina", 11.0, datetime(2026, 10, 5, 12, 40))
    isole = creer_paiement("Lina", 2.0, datetime(2026, 10, 5, 3, 0), "Canada")
    assert detecteur_entraine.score_isolement(isole, historique) > detecteur_entraine.score_isolement(ordinaire, historique)


def test_ne_juge_pas_sans_historique_suffisant(detecteur_entraine, septembre):
    paiement = creer_paiement("Lina", 2.0, datetime(2026, 10, 5, 3, 0), "Canada")
    signal = detecteur_entraine.analyser(paiement, historique_de("Lina", septembre)[:HISTORIQUE_MINIMUM - 1])
    assert not signal.declenche


def test_refuse_d_analyser_avant_l_entrainement(septembre):
    paiement = creer_paiement("Lina", 11.0, datetime(2026, 10, 5, 12, 40))
    with pytest.raises(RuntimeError):
        creer_detecteur().analyser(paiement, historique_de("Lina", septembre))


def test_refuse_un_entrainement_avec_trop_peu_de_paiements():
    with pytest.raises(ValueError):
        creer_detecteur().entrainer(paiements_ordinaires("Lina", 10.0, 12)[:HISTORIQUE_MINIMUM + 2])


def test_refuse_des_reglages_absurdes():
    extracteur = ExtracteurCaracteristiques(ecart_heures=1, fenetre_minutes=20)
    with pytest.raises(ValueError):
        DetecteurLOF(extracteur, 0, SEUIL, POIDS, HISTORIQUE_MINIMUM)
    with pytest.raises(ValueError):
        DetecteurLOF(extracteur, NOMBRE_VOISINS, SEUIL, 1.5, HISTORIQUE_MINIMUM)


def test_lof_s_intègre_au_pipeline_sans_modification_du_pipeline(detecteur_entraine, septembre):
    paiement = creer_paiement("Lina", 2.0, datetime(2026, 10, 5, 3, 0), "Canada")
    historique = historique_de("Lina", septembre)
    pipeline = Pipeline(
        [detecteur_entraine],
        ScoreRisque(seuil_alerte=0.25),
    )

    alerte = pipeline.analyser_transaction(paiement, historique)

    assert alerte is not None
    assert alerte.signaux[0].raison == "combinaison inhabituelle repérée par le modèle"