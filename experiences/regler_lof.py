"""Partie A — Expérience : mesurer l'effet des réglages du LOF (seuil et poids) sur le vrai fichier.

À lancer depuis la racine du projet :  py -m experiences.regler_lof
"""

from datetime import datetime

from fraude.caracteristiques import ExtracteurCaracteristiques
from fraude.chargeur import ChargeurCSV
from fraude.detecteurs.lof import DetecteurLOF
from fraude.evaluation import Evaluateur
from fraude.pipeline import Pipeline
from fraude.score import ScoreRisque
from main import CHEMIN_CONFIG, charger_config, construire_detecteurs

FIN_APPRENTISSAGE = datetime(2026, 10, 1)
NOMBRE_VOISINS = 20
ECART_HEURES = 1
FENETRE_MINUTES = 20
SEUILS_ESSAYES = (2.5, 3.0, 4.0)
POIDS_ESSAYES = (0.3,)


def mesurer(detecteurs, transactions, etiquettes, seuil_alerte):
    """Analyse tout le fichier avec ces détecteurs et compare aux vraies fraudes."""
    alertes = Pipeline(detecteurs, ScoreRisque(seuil_alerte)).analyser_tout(transactions)
    return Evaluateur().evaluer(alertes, etiquettes)


def afficher(nom, metriques):
    print(f"{nom:<30} trouvées {metriques.trouvees:>2}/{metriques.total_fraudes}"
          f"  fausses alertes {metriques.fausses_alertes:>2}"
          f"  précision {metriques.precision:.0%}  rappel {metriques.rappel:.0%}")


def lancer():
    config = charger_config(CHEMIN_CONFIG)
    transactions, etiquettes = ChargeurCSV().charger(config["fichiers"]["paiements"])
    apprentissage = [t for t in transactions if t.date_heure < FIN_APPRENTISSAGE]
    extracteur = ExtracteurCaracteristiques(ECART_HEURES, FENETRE_MINUTES)

    afficher("v2 (sans LOF)", mesurer(construire_detecteurs(config, "v2"), transactions, etiquettes,
                                      config["seuil_alerte"]))
    for poids in POIDS_ESSAYES:
        for seuil in SEUILS_ESSAYES:
            lof = DetecteurLOF(extracteur, NOMBRE_VOISINS, seuil, poids, config["historique_minimum"])
            lof.entrainer(apprentissage)
            detecteurs = construire_detecteurs(config, "v2") + [lof]
            afficher(f"v2 + LOF seuil {seuil:g} poids {poids}",
                     mesurer(detecteurs, transactions, etiquettes, config["seuil_alerte"]))


if __name__ == "__main__":
    lancer()