"""Partie A — Tests des détecteurs seuil, fréquence et lieu."""

from datetime import datetime, timedelta

import pytest

from fraude.detecteurs.frequence import DetecteurFrequence
from fraude.detecteurs.lieu import DetecteurLieu
from fraude.detecteurs.seuil import DetecteurSeuil
from fraude.transaction import Transaction

SEUIL = 1000
POIDS = 0.5
NOMBRE_MAX = 4
FENETRE_MINUTES = 10
HISTORIQUE_MINIMUM = 5
DEBUT = datetime(2026, 9, 1, 12, 0)


def creer_paiement(montant: float = 10.0, minute: int = 0, pays: str = "France") -> Transaction:
    """Paiement de Camille, `minute` minutes après midi le 01/09/2026."""
    return Transaction(f"T{minute}", "Camille", montant, DEBUT + timedelta(minutes=minute), "Paris", pays)


def creer_detecteur_seuil():
    return DetecteurSeuil(seuil=SEUIL, poids=POIDS)


def creer_detecteur_frequence():
    return DetecteurFrequence(nombre_max=NOMBRE_MAX, fenetre_minutes=FENETRE_MINUTES, poids=POIDS)

def creer_detecteur_lieu():
    return DetecteurLieu(poids=POIDS, historique_minimum=HISTORIQUE_MINIMUM)


def historique_en_france(nombre: int = HISTORIQUE_MINIMUM) -> list[Transaction]:
    """`nombre` paiements passés, tous en France."""
    return [creer_paiement(minute=m) for m in range(nombre)]

# ---------- Seuil ----------

def test_seuil_montant_egal_ne_declenche_pas():
    assert creer_detecteur_seuil().analyser(creer_paiement(montant=1000), []).declenche is False


def test_seuil_montant_au_dessus_declenche():
    signal = creer_detecteur_seuil().analyser(creer_paiement(montant=1000.01), [])
    assert signal.declenche is True
    assert signal.poids == POIDS


def test_seuil_montant_en_dessous_ne_declenche_pas():
    assert creer_detecteur_seuil().analyser(creer_paiement(montant=999), []).declenche is False


# ---------- Fréquence ----------

def test_frequence_trop_de_paiements_dans_la_fenetre_declenche():
    historique = [creer_paiement(minute=m) for m in (22, 24, 26, 28)]
    signal = creer_detecteur_frequence().analyser(creer_paiement(minute=30), historique)
    assert signal.declenche is True


def test_frequence_juste_au_maximum_ne_declenche_pas():
    historique = [creer_paiement(minute=m) for m in (24, 26, 28)]
    assert creer_detecteur_frequence().analyser(creer_paiement(minute=30), historique).declenche is False


def test_frequence_ignore_les_paiements_hors_fenetre():
    historique = [creer_paiement(minute=m) for m in (0, 5, 10, 15)]
    assert creer_detecteur_frequence().analyser(creer_paiement(minute=30), historique).declenche is False


# ---------- Lieu ----------

def test_lieu_pays_jamais_visite_declenche():
    signal = creer_detecteur_lieu().analyser(creer_paiement(minute=60, pays="Canada"), historique_en_france())
    assert signal.declenche is True
    assert signal.poids == POIDS


def test_lieu_pays_habituel_ne_declenche_pas():
    signal = creer_detecteur_lieu().analyser(creer_paiement(minute=60), historique_en_france())
    assert signal.declenche is False


def test_lieu_pays_deja_visite_ne_declenche_pas():
    historique = historique_en_france() + [creer_paiement(minute=30, pays="Canada")]
    signal = creer_detecteur_lieu().analyser(creer_paiement(minute=60, pays="Canada"), historique)
    assert signal.declenche is False


def test_lieu_historique_insuffisant_ne_conclut_pas():
    historique = historique_en_france(HISTORIQUE_MINIMUM - 1)
    signal = creer_detecteur_lieu().analyser(creer_paiement(minute=60, pays="Canada"), historique)
    assert signal.declenche is False
    assert signal.raison == "historique insuffisant"


def test_lieu_poids_invalide_refuse():
    with pytest.raises(ValueError):
        DetecteurLieu(poids=1.5, historique_minimum=HISTORIQUE_MINIMUM)