"""Partie C — Point de lancement en ligne de commande. Voir CONTRAT.md, section 11."""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

from fraude.alerte import Alerte
from fraude.chargeur import ChargeurCSV
from fraude.detecteurs.base import Detecteur
from fraude.detecteurs.frequence import DetecteurFrequence
from fraude.detecteurs.horaire import DetecteurHoraire
from fraude.detecteurs.lieu import DetecteurLieu
from fraude.detecteurs.seuil import DetecteurSeuil
from fraude.detecteurs.statistique import DetecteurStatistique
from fraude.evaluation import Evaluateur, Metriques
from fraude.examen import Examinateur
from fraude.generateur import GenerateurDonnees
from fraude.menu_demo import MenuDemo
from fraude.pipeline import Pipeline
from fraude.rapports.base import Rapport
from fraude.rapports.bilan import RapportBilan
from fraude.rapports.console import RapportConsole
from fraude.rapports.export_csv import RapportCSV
from fraude.score import ScoreRisque
from fraude.transaction import Transaction

CHEMIN_CONFIG = "config.json"
VERSION_DEMO = "v2"


# ---------- Fabrication des détecteurs à partir de config.json ----------

def _creer_seuil(reglages: dict, historique_minimum: int) -> Detecteur:
    return DetecteurSeuil(reglages["seuil"], reglages["poids"])


def _creer_frequence(reglages: dict, historique_minimum: int) -> Detecteur:
    return DetecteurFrequence(reglages["nombre_max"], reglages["fenetre_minutes"], reglages["poids"])


def _creer_horaire(reglages: dict, historique_minimum: int) -> Detecteur:
    return DetecteurHoraire(reglages["poids"], historique_minimum)


def _creer_lieu(reglages: dict, historique_minimum: int) -> Detecteur:
    return DetecteurLieu(reglages["poids"], historique_minimum)


def _creer_statistique(reglages: dict, historique_minimum: int) -> Detecteur:
    return DetecteurStatistique(reglages["ecarts_types_max"], reglages["poids"], historique_minimum)


# Ajouter un détecteur = écrire sa petite fonction et l'ajouter ici, sans toucher au reste.
FABRIQUES_DETECTEURS = {
    "seuil": _creer_seuil,
    "frequence": _creer_frequence,
    "horaire": _creer_horaire,
    "lieu": _creer_lieu,
    "statistique": _creer_statistique,
}


def construire_detecteurs(config: dict, version: str) -> list[Detecteur]:
    """Crée les détecteurs listés pour cette version dans config.json."""
    versions = config["detecteurs_par_version"]
    if version not in versions:
        raise ValueError(f"Version inconnue : {version} (versions possibles : {', '.join(versions)})")

    detecteurs = []
    for nom in versions[version]:
        if nom not in FABRIQUES_DETECTEURS:
            raise ValueError(f"Le détecteur « {nom} » n'est pas encore disponible.")
        fabrique = FABRIQUES_DETECTEURS[nom]
        detecteurs.append(fabrique(config["detecteurs"][nom], config["historique_minimum"]))
    return detecteurs


def construire_detecteurs_nommes(config: dict, version: str) -> dict[str, Detecteur]:
    """Les détecteurs d'une version, avec le nom qu'ils portent dans config.json."""
    return dict(zip(config["detecteurs_par_version"][version], construire_detecteurs(config, version)))


def construire_pipeline(config: dict, version: str) -> Pipeline:
    """Assemble le pipeline d'une version avec le seuil d'alerte de config.json."""
    return Pipeline(construire_detecteurs(config, version), ScoreRisque(config["seuil_alerte"]))


# ---------- Les actions du programme ----------

def _analyser(
    config: dict, transactions: list[Transaction], etiquettes: dict[str, bool], version: str
) -> tuple[list[Alerte], Metriques]:
    """Analyse les paiements avec une version, puis évalue le résultat."""
    alertes = construire_pipeline(config, version).analyser_tout(transactions)
    return alertes, Evaluateur().evaluer(alertes, etiquettes)


def lancer_analyse(config: dict, chemin_fichier: str, version: str) -> None:
    """Charge les paiements, les analyse, évalue le résultat et produit les rapports."""
    transactions, etiquettes = ChargeurCSV().charger(chemin_fichier)
    alertes, metriques = _analyser(config, transactions, etiquettes, version)
    chemin_export = config["fichiers"]["alertes"]
    rapports: list[Rapport] = [RapportConsole(), RapportCSV(chemin_export)]
    for rapport in rapports:
        rapport.ecrire(alertes, metriques)
    print(f"Alertes exportées dans : {chemin_export}")


def rich_disponible() -> bool:
    """Vrai si la bibliothèque rich (bonus) est installée : l'interface « FRAUDE » est alors utilisée."""
    return importlib.util.find_spec("rich") is not None


def lancer_bilan(config: dict, chemin_fichier: str) -> None:
    """Analyse les mêmes paiements avec chaque version, puis compare les résultats côte à côte."""
    transactions, etiquettes = ChargeurCSV().charger(chemin_fichier)
    versions = config["detecteurs_par_version"]
    metriques_par_version = {
        version: _analyser(config, transactions, etiquettes, version)[1] for version in versions
    }
    if not rich_disponible():
        RapportBilan().ecrire(metriques_par_version)
        return
    from rich.console import Console

    from fraude.interface import EcranComparaison

    EcranComparaison(Console()).afficher(metriques_par_version, versions, len(transactions))


def lancer_demo(config: dict) -> None:
    """Ouvre le menu de démo : le public compose un paiement de Camille, analysé par la v2.

    Avec la bibliothèque rich, le verdict s'affiche dans l'interface « FRAUDE » ;
    sans elle, le menu en texte simple suffit.
    """
    transactions, _ = ChargeurCSV().charger(config["fichiers"]["paiements"])
    menu = MenuDemo(config["demo"], construire_pipeline(config, VERSION_DEMO), transactions)
    if not rich_disponible():
        menu.lancer()
        return
    from rich.console import Console

    from fraude.interface import EcranVerdict

    paiement = menu.composer_paiement()
    detecteurs = construire_detecteurs_nommes(config, VERSION_DEMO)
    examinateur = Examinateur(detecteurs, ScoreRisque(config["seuil_alerte"]))
    EcranVerdict(Console(), config["seuil_alerte"]).afficher(examinateur.examiner(paiement, transactions))


def generer_donnees(config: dict) -> None:
    """Fabrique le fichier de paiements fictifs avec le générateur."""
    chemin = config["fichiers"]["paiements"]
    GenerateurDonnees(config).generer(chemin)
    print(f"Fichier de paiements créé : {chemin}")


# ---------- Lecture de la ligne de commande ----------

def charger_config(chemin: str) -> dict:
    """Lit les réglages du projet."""
    with Path(chemin).open(encoding="utf-8") as fichier:
        return json.load(fichier)


def lire_arguments(arguments: list[str] | None = None) -> argparse.Namespace:
    """Comprend les options tapées après « python main.py »."""
    lecteur = argparse.ArgumentParser(description="Détecteur de paiements suspects.")
    lecteur.add_argument("--fichier", help="fichier CSV de paiements à analyser")
    lecteur.add_argument("--version", default="v1", help="version des détecteurs : v1 ou v2")
    lecteur.add_argument("--bilan", action="store_true", help="comparer toutes les versions côte à côte")
    lecteur.add_argument("--generer", action="store_true", help="fabriquer le fichier de paiements")
    lecteur.add_argument("--demo", action="store_true", help="ouvrir le menu de démonstration")
    return lecteur.parse_args(arguments)


def main(arguments: list[str] | None = None) -> None:
    """Lance l'action demandée et affiche un message clair en cas d'erreur."""
    options = lire_arguments(arguments)
    try:
        config = charger_config(CHEMIN_CONFIG)
        chemin_fichier = options.fichier or config["fichiers"]["paiements"]
        if options.generer:
            generer_donnees(config)
        elif options.demo:
            lancer_demo(config)
        elif options.bilan:
            lancer_bilan(config, chemin_fichier)
        else:
            lancer_analyse(config, chemin_fichier, options.version)
    except (FileNotFoundError, ValueError) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
