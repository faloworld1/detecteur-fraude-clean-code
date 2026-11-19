"""Partie A — DetecteurLOF : un détecteur de machine learning qui repère les paiements isolés."""

from collections import defaultdict

from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler

from fraude.caracteristiques import ExtracteurCaracteristiques
from fraude.detecteurs.base import Signal, valider_poids
from fraude.detecteurs.habitudes import DetecteurHabitudes
from fraude.transaction import Transaction


class DetecteurLOF(DetecteurHabitudes):
    """Signale un paiement beaucoup plus isolé que ses voisins (Local Outlier Factor).

    Le modèle est non supervisé : il apprend à quoi ressemblent des paiements ordinaires,
    sans jamais savoir lesquels sont des fraudes.
    """

    def __init__(self, extracteur: ExtracteurCaracteristiques, nombre_voisins: int,
                 seuil: float, poids: float, historique_minimum: int):
        super().__init__(historique_minimum)
        valider_poids(poids)
        if nombre_voisins < 1 or seuil <= 0:
            raise ValueError("Le nombre de voisins et le seuil doivent être positifs.")
        self._extracteur = extracteur
        self._nombre_voisins = nombre_voisins
        self._seuil = seuil
        self._poids = poids
        self._normaliseur = StandardScaler()
        self._modele = LocalOutlierFactor(n_neighbors=nombre_voisins, novelty=True)
        self._est_entraine = False

    def entrainer(self, transactions: list[Transaction]) -> None:
        """Apprend à partir de paiements passés (par exemple ceux de septembre)."""
        exemples = self._exemples(transactions)
        if len(exemples) <= self._nombre_voisins:
            raise ValueError(f"Pas assez de paiements pour entraîner le modèle : {len(exemples)}.")
        self._modele.fit(self._normaliseur.fit_transform(exemples))
        self._est_entraine = True

    def analyser(self, transaction: Transaction, historique: list[Transaction]) -> Signal:
        signal_historique = self.signal_si_historique_insuffisant(historique)
        if signal_historique is not None:
            return signal_historique
        if self.score_isolement(transaction, historique) > self._seuil:
            return Signal(True, self._poids, "combinaison inhabituelle repérée par le modèle")
        return Signal(False, 0.0, "")

    def score_isolement(self, transaction: Transaction, historique: list[Transaction]) -> float:
        """Environ 1 = aussi entouré que ses voisins ; nettement plus que 1 = isolé."""
        if not self._est_entraine:
            raise RuntimeError("Le modèle doit être entraîné avant d'analyser un paiement.")
        caracteristiques = [self._extracteur.extraire(transaction, historique)]
        return float(-self._modele.score_samples(self._normaliseur.transform(caracteristiques))[0])

    def _exemples(self, transactions: list[Transaction]) -> list[list[float]]:
        """Les 4 nombres de chaque paiement qui a assez d'historique avant lui."""
        par_client = defaultdict(list)
        for paiement in sorted(transactions, key=lambda t: t.date_heure):
            par_client[paiement.client].append(paiement)
        exemples = []
        for paiements in par_client.values():
            for paiement in paiements:
                historique = [p for p in paiements if p.date_heure < paiement.date_heure]
                if self.historique_suffisant(historique):
                    exemples.append(self._extracteur.extraire(paiement, historique))
        return exemples