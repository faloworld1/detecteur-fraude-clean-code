"""Tests de la Partie A : ExtracteurCaracteristiques (les 4 nombres donnés au modèle LOF)."""

import math
from datetime import datetime, timedelta

import pytest

from fraude.caracteristiques import NOMS_CARACTERISTIQUES, ExtracteurCaracteristiques
from fraude.transaction import Transaction

ECART_HEURES = 1
FENETRE_MINUTES = 20
MIDI = datetime(2026, 9, 1, 12, 0)


def creer_paiement(montant=10.0, date_heure=MIDI, pays="France"):
    return Transaction("T", "Camille", montant, date_heure, "Paris", pays)


def creer_extracteur():
    return ExtracteurCaracteristiques(ECART_HEURES, FENETRE_MINUTES)


def historique_a_midi(nombre=5, montant=10.0):
    """`nombre` paiements à midi, en France, un par jour."""
    return [creer_paiement(montant, MIDI + timedelta(days=jour)) for jour in range(nombre)]


def test_renvoie_quatre_nombres():
    resultat = creer_extracteur().extraire(creer_paiement(), historique_a_midi())
    assert len(resultat) == len(NOMS_CARACTERISTIQUES) == 4


def test_paiement_habituel_donne_des_valeurs_normales():
    paiement = creer_paiement(10.0, MIDI + timedelta(days=10))
    ecart_montant, part_heure, nouveau_pays, recents = creer_extracteur().extraire(paiement, historique_a_midi())
    assert ecart_montant == pytest.approx(0.0)
    assert part_heure == 1.0
    assert nouveau_pays == 0.0
    assert recents == 0.0


def test_deux_fois_plus_et_deux_fois_moins_pesent_autant():
    extracteur = creer_extracteur()
    plus = extracteur.extraire(creer_paiement(20.0), historique_a_midi())[0]
    moins = extracteur.extraire(creer_paiement(5.0), historique_a_midi())[0]
    assert plus == pytest.approx(math.log(2))
    assert moins == pytest.approx(-plus)


def test_paiement_de_nuit_a_l_etranger():
    paiement = creer_paiement(2.0, datetime(2026, 12, 1, 3, 0), "Canada")
    _, part_heure, nouveau_pays, _ = creer_extracteur().extraire(paiement, historique_a_midi())
    assert part_heure == 0.0
    assert nouveau_pays == 1.0


def test_minuit_est_proche_de_23_heures():
    historique = [creer_paiement(10.0, datetime(2026, 9, jour, 23, 30)) for jour in range(1, 6)]
    paiement = creer_paiement(10.0, datetime(2026, 9, 10, 0, 15))
    assert creer_extracteur().extraire(paiement, historique)[1] == 1.0


def test_compte_seulement_les_paiements_juste_avant():
    debut = datetime(2026, 9, 20, 15, 0)
    historique = historique_a_midi() + [creer_paiement(10.0, debut + timedelta(minutes=m)) for m in (0, 5, 10)]
    paiement = creer_paiement(10.0, debut + timedelta(minutes=25))
    assert creer_extracteur().extraire(paiement, historique)[3] == 2.0   # 15:05 et 15:10, pas 15:00


def test_refuse_un_historique_vide():
    with pytest.raises(ValueError):
        creer_extracteur().extraire(creer_paiement(), [])


def test_refuse_un_montant_nul():
    with pytest.raises(ValueError):
        creer_extracteur().extraire(creer_paiement(0.0), historique_a_midi())


def test_refuse_des_reglages_absurdes():
    with pytest.raises(ValueError):
        ExtracteurCaracteristiques(ECART_HEURES, 0)




def test_extraire_tout_ignore_les_paiements_sans_historique_suffisant():
    paiements = historique_a_midi(nombre=8)
    resultats = creer_extracteur().extraire_tout(paiements, historique_minimum=5)
    assert [paiement for paiement, _ in resultats] == paiements[5:]
    assert all(len(nombres) == 4 for _, nombres in resultats)