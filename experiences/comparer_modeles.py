"""Partie A — Expérience : comparer 6 modèles, puis confirmer le réglage du LOF sur 10 autres fichiers.

À lancer depuis la racine du projet :  py -m experiences.comparer_modeles   (1 à 3 minutes)

Les fichiers sont générés avec les graines 1 à 10, pas 42 : le réglage du LOF a été choisi
sur le fichier de la graine 42, on le vérifie donc sur des données qu'il n'a jamais vues.
"""

import tempfile
import warnings
from datetime import datetime
from pathlib import Path

from sklearn.covariance import EllipticEnvelope
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

from fraude.caracteristiques import ExtracteurCaracteristiques
from fraude.chargeur import ChargeurCSV
from fraude.detecteurs.lof import DetecteurLOF
from fraude.evaluation import Evaluateur
from fraude.generateur import GenerateurDonnees
from fraude.pipeline import Pipeline
from fraude.score import ScoreRisque
from main import CHEMIN_CONFIG, charger_config, construire_detecteurs

GRAINES = range(1, 11)
PAIEMENTS_SIGNALES = 15   # chaque modèle signale ses 15 paiements les plus suspects par fichier
GRAINE_DES_MODELES = 0

# Non supervisés : ils n'utilisent jamais les étiquettes. Supervisés : ils apprennent avec.
MODELES_NON_SUPERVISES = {
    "Local Outlier Factor": lambda: LocalOutlierFactor(n_neighbors=20, novelty=True),
    "One-Class SVM": lambda: OneClassSVM(nu=0.01),
    "Elliptic Envelope": lambda: EllipticEnvelope(support_fraction=0.9, random_state=GRAINE_DES_MODELES),
    "Isolation Forest": lambda: IsolationForest(n_estimators=200, random_state=GRAINE_DES_MODELES),
}
MODELES_SUPERVISES = {
    "Régression logistique": lambda: LogisticRegression(class_weight="balanced", max_iter=1000),
    "Random Forest": lambda: RandomForestClassifier(200, class_weight="balanced", random_state=GRAINE_DES_MODELES),
}


def generer_fichier(config: dict, graine: int, dossier: Path) -> tuple[list, dict]:
    """Fabrique un fichier de paiements avec cette graine, puis le relit avec le chargeur."""
    chemin = dossier / f"paiements_{graine}.csv"
    GenerateurDonnees(dict(config, generateur=dict(config["generateur"], graine=graine))).generer(str(chemin))
    return ChargeurCSV().charger(str(chemin))


def comparer_modeles(config: dict, fichiers: list, fin_apprentissage: datetime) -> None:
    """Partie 1 : chaque modèle apprend sur septembre et signale ses paiements les plus suspects d'octobre-novembre."""
    reglages = config["detecteurs"]["lof"]
    extracteur = ExtracteurCaracteristiques(reglages["ecart_heures"], reglages["fenetre_minutes"])
    trouvees = {nom: [] for nom in {**MODELES_NON_SUPERVISES, **MODELES_SUPERVISES}}
    total_fraudes = 0
    for transactions, etiquettes in fichiers:
        exemples = extracteur.extraire_tout(transactions, config["historique_minimum"])
        appris = [(p, n) for p, n in exemples if p.date_heure < fin_apprentissage]
        juges = [(p, n) for p, n in exemples if p.date_heure >= fin_apprentissage]
        normaliseur = StandardScaler().fit([n for _, n in appris])
        x_appris = normaliseur.transform([n for _, n in appris])
        x_juges = normaliseur.transform([n for _, n in juges])
        y_appris = [etiquettes[p.id_transaction] for p, _ in appris]
        fraudes_jugees = [etiquettes[p.id_transaction] for p, _ in juges]
        total_fraudes += sum(fraudes_jugees)
        for nom, creer in MODELES_NON_SUPERVISES.items():
            with warnings.catch_warnings():
                # Elliptic Envelope affiche des avertissements de calcul : certaines colonnes
                # (comme « nouveau pays ») valent presque toujours 0. On les masque ici seulement.
                warnings.simplefilter("ignore", RuntimeWarning)
                scores = -creer().fit(x_appris).score_samples(x_juges)
            trouvees[nom].append(_fraudes_parmi_les_plus_suspects(scores, fraudes_jugees))
        for nom, creer in MODELES_SUPERVISES.items():
            scores = creer().fit(x_appris, y_appris).predict_proba(x_juges)[:, 1]
            trouvees[nom].append(_fraudes_parmi_les_plus_suspects(scores, fraudes_jugees))

    print(f"\n=== Partie 1 : 6 modèles, {len(fichiers)} fichiers, {total_fraudes} fraudes en octobre-novembre ===")
    for nom, par_fichier in sorted(trouvees.items(), key=lambda element: -sum(element[1])):
        type_modele = "supervisé" if nom in MODELES_SUPERVISES else "non supervisé"
        total = sum(par_fichier)
        print(f"{nom:<24} {type_modele:<14} {total:>3}/{total_fraudes} ({total / total_fraudes:.0%})"
              f"   par fichier : de {min(par_fichier)} à {max(par_fichier)}")


def confirmer_reglage(config: dict, fichiers: list, fin_apprentissage: datetime) -> None:
    """Partie 2 : la v2, puis la v2 + LOF avec les réglages de config.json, sur les mêmes fichiers."""
    resultats = {"v2": [0, 0, 0], "v2 + LOF": [0, 0, 0]}   # trouvées, fausses alertes, fraudes
    for transactions, etiquettes in fichiers:
        lof = creer_lof(config)
        lof.entrainer([t for t in transactions if t.date_heure < fin_apprentissage])
        versions = {"v2": construire_detecteurs(config, "v2"), "v2 + LOF": construire_detecteurs(config, "v2") + [lof]}
        for nom, detecteurs in versions.items():
            alertes = Pipeline(detecteurs, ScoreRisque(config["seuil_alerte"])).analyser_tout(transactions)
            metriques = Evaluateur().evaluer(alertes, etiquettes)
            resultats[nom][0] += metriques.trouvees
            resultats[nom][1] += metriques.fausses_alertes
            resultats[nom][2] += metriques.total_fraudes

    reglages = config["detecteurs"]["lof"]
    print(f"\n=== Partie 2 : réglage du LOF (seuil {reglages['seuil']}, poids {reglages['poids']}) sur {len(fichiers)} fichiers ===")
    for nom, (trouvees, fausses, fraudes) in resultats.items():
        precision = trouvees / (trouvees + fausses) if trouvees + fausses else 0.0
        print(f"{nom:<10} trouvées {trouvees:>3}/{fraudes}  fausses alertes {fausses:>3}"
              f"  précision {precision:.0%}  rappel {trouvees / fraudes:.0%}")


def creer_lof(config: dict) -> DetecteurLOF:
    reglages = config["detecteurs"]["lof"]
    extracteur = ExtracteurCaracteristiques(reglages["ecart_heures"], reglages["fenetre_minutes"])
    return DetecteurLOF(extracteur, reglages["nombre_voisins"], reglages["seuil"], reglages["poids"],
                        config["historique_minimum"])


def _fraudes_parmi_les_plus_suspects(scores, fraudes: list[bool]) -> int:
    """Nombre de vraies fraudes parmi les PAIEMENTS_SIGNALES scores les plus élevés."""
    ordre = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    return sum(fraudes[i] for i in ordre[:PAIEMENTS_SIGNALES])


def lancer():
    config = charger_config(CHEMIN_CONFIG)
    fin_apprentissage = datetime.fromisoformat(config["detecteurs"]["lof"]["fin_apprentissage"])
    with tempfile.TemporaryDirectory() as dossier:
        print(f"Génération de {len(GRAINES)} fichiers de paiements…")
        fichiers = [generer_fichier(config, graine, Path(dossier)) for graine in GRAINES]
    comparer_modeles(config, fichiers, fin_apprentissage)
    confirmer_reglage(config, fichiers, fin_apprentissage)


if __name__ == "__main__":
    lancer()